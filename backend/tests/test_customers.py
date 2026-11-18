import pytest
from fastapi.testclient import TestClient
from postgrest.exceptions import APIError

from app.main import app
from tests.support import USER_ID, auth_header, make_token, set_crm_database

client = TestClient(app)

CUSTOMER_ID = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
OTHER_ID = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
UNKNOWN_ID = "99999999-9999-4999-8999-999999999999"
NOW = "2026-10-25T10:00:00+00:00"


def make_customer(
    id=CUSTOMER_ID, full_name="Marta Ruiz", email="marta@example.com", **extra
):
    return {
        "id": id,
        "full_name": full_name,
        "email": email,
        "phone": None,
        "company": None,
        "notes": None,
        "created_at": NOW,
        "updated_at": NOW,
        **extra,
    }


@pytest.fixture
def db():
    return set_crm_database(
        "seller",
        [
            make_customer(),
            make_customer(
                OTHER_ID, "Pedro Gil", "pedro@example.com", company="Tienda Sol"
            ),
        ],
    )


def headers(private_key):
    return auth_header(make_token(private_key))


# ---- access control ----


@pytest.mark.parametrize(
    ("role", "expected"),
    [
        ("pending", 403),
        ("warehouse", 403),
        ("seller", 200),
        ("manager", 200),
        ("admin", 200),
    ],
)
def test_customer_access_by_role(private_key, role, expected):
    set_crm_database(role, [make_customer()])

    response = client.get("/api/crm/customers", headers=headers(private_key))

    assert response.status_code == expected
    if expected == 403:
        assert "marta@example.com" not in response.text


def test_customers_require_authentication(private_key, db):
    assert client.get("/api/crm/customers").status_code == 401
    assert (
        client.post("/api/crm/customers", json={"full_name": "Ana"}).status_code == 401
    )
    assert client.delete(f"/api/crm/customers/{CUSTOMER_ID}").status_code == 401


@pytest.mark.parametrize("role", ["pending", "warehouse"])
def test_roles_without_crm_cannot_write(private_key, role):
    database = set_crm_database(role, [make_customer()])

    create = client.post(
        "/api/crm/customers", json={"full_name": "Nuevo"}, headers=headers(private_key)
    )
    delete = client.delete(
        f"/api/crm/customers/{CUSTOMER_ID}", headers=headers(private_key)
    )

    assert create.status_code == 403
    assert delete.status_code == 403
    assert len(database.tables["customers"]) == 1


# ---- list and search ----


def test_list_returns_items_and_total(private_key, db):
    response = client.get("/api/crm/customers", headers=headers(private_key))

    body = response.json()
    assert response.status_code == 200
    assert body["total"] == 2
    assert [item["full_name"] for item in body["items"]] == ["Marta Ruiz", "Pedro Gil"]


def test_search_filters_by_name_email_and_company(private_key, db):
    for term, expected in [("marta", 1), ("PEDRO@", 1), ("tienda", 1), ("zzz", 0)]:
        response = client.get(
            "/api/crm/customers", params={"search": term}, headers=headers(private_key)
        )
        assert response.json()["total"] == expected, term


def test_search_special_characters_cannot_break_the_filter(private_key, db):
    response = client.get(
        "/api/crm/customers",
        params={"search": "x),email.ilike.%,full_name.eq.("},
        headers=headers(private_key),
    )

    assert response.status_code == 200


def test_pagination(private_key, db):
    response = client.get(
        "/api/crm/customers",
        params={"limit": 1, "offset": 1},
        headers=headers(private_key),
    )

    body = response.json()
    assert body["total"] == 2
    assert [item["full_name"] for item in body["items"]] == ["Pedro Gil"]


@pytest.mark.parametrize(
    "params", [{"limit": 0}, {"limit": 101}, {"offset": -1}, {"search": "a" * 101}]
)
def test_list_rejects_invalid_parameters(private_key, db, params):
    response = client.get(
        "/api/crm/customers", params=params, headers=headers(private_key)
    )

    assert response.status_code == 422


# ---- create ----


def test_create_customer(private_key, db):
    response = client.post(
        "/api/crm/customers",
        json={
            "full_name": "  Laura Mora  ",
            "email": "Laura@Example.COM",
            "phone": "+57 300 123 4567",
            "company": "Mora SAS",
            "notes": "Cliente frecuente",
        },
        headers=headers(private_key),
    )

    body = response.json()
    assert response.status_code == 201
    assert body["full_name"] == "Laura Mora"
    assert body["email"] == "laura@example.com"
    assert body["phone"] == "+57 300 123 4567"
    assert db.tables["customers"][-1]["created_by"] == USER_ID


def test_create_with_only_a_name_and_blank_optionals(private_key, db):
    response = client.post(
        "/api/crm/customers",
        json={
            "full_name": "Solo Nombre",
            "email": "",
            "phone": "  ",
            "company": "",
            "notes": "",
        },
        headers=headers(private_key),
    )

    body = response.json()
    assert response.status_code == 201
    assert body["email"] is None
    assert body["phone"] is None
    assert body["company"] is None


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"full_name": "A"},
        {"full_name": "x" * 121},
        {"full_name": "Ana López", "email": "not-an-email"},
        {"full_name": "Ana López", "phone": "abc"},
        {"full_name": "Ana López", "phone": "123"},
        {"full_name": "Ana López", "notes": "x" * 1001},
        {"full_name": "Ana López", "company": "x" * 121},
        {"full_name": "Ana López", "id": CUSTOMER_ID},
        {"full_name": "Ana López", "created_by": OTHER_ID},
    ],
)
def test_create_rejects_invalid_data(private_key, db, payload):
    response = client.post(
        "/api/crm/customers", json=payload, headers=headers(private_key)
    )

    assert response.status_code == 422
    assert len(db.tables["customers"]) == 2


def test_create_duplicate_email_returns_409(private_key, db):
    response = client.post(
        "/api/crm/customers",
        json={"full_name": "Otra Marta", "email": "MARTA@example.com"},
        headers=headers(private_key),
    )

    assert response.status_code == 409
    assert len(db.tables["customers"]) == 2


# ---- read one ----


def test_get_customer(private_key, db):
    response = client.get(
        f"/api/crm/customers/{CUSTOMER_ID}", headers=headers(private_key)
    )

    assert response.status_code == 200
    assert response.json()["email"] == "marta@example.com"


def test_get_unknown_customer_returns_404(private_key, db):
    response = client.get(
        f"/api/crm/customers/{UNKNOWN_ID}", headers=headers(private_key)
    )

    assert response.status_code == 404


def test_customer_id_must_be_a_uuid(private_key, db):
    response = client.get("/api/crm/customers/not-a-uuid", headers=headers(private_key))

    assert response.status_code == 422


# ---- update ----


def test_update_changes_only_sent_fields(private_key, db):
    response = client.patch(
        f"/api/crm/customers/{CUSTOMER_ID}",
        json={"company": "Ruiz & Co"},
        headers=headers(private_key),
    )

    body = response.json()
    assert response.status_code == 200
    assert body["company"] == "Ruiz & Co"
    assert body["full_name"] == "Marta Ruiz"
    assert body["email"] == "marta@example.com"


def test_update_can_clear_an_optional_field(private_key, db):
    response = client.patch(
        f"/api/crm/customers/{CUSTOMER_ID}",
        json={"email": ""},
        headers=headers(private_key),
    )

    assert response.status_code == 200
    assert response.json()["email"] is None


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"full_name": None},
        {"full_name": ""},
        {"email": "bad"},
        {"role": "admin"},
        {"id": OTHER_ID},
    ],
)
def test_update_rejects_invalid_data(private_key, db, payload):
    response = client.patch(
        f"/api/crm/customers/{CUSTOMER_ID}", json=payload, headers=headers(private_key)
    )

    assert response.status_code == 422
    assert db.tables["customers"][0]["full_name"] == "Marta Ruiz"


def test_update_to_an_existing_email_returns_409(private_key, db):
    response = client.patch(
        f"/api/crm/customers/{CUSTOMER_ID}",
        json={"email": "pedro@example.com"},
        headers=headers(private_key),
    )

    assert response.status_code == 409


def test_update_keeping_own_email_is_allowed(private_key, db):
    response = client.patch(
        f"/api/crm/customers/{CUSTOMER_ID}",
        json={"email": "marta@example.com", "notes": "ok"},
        headers=headers(private_key),
    )

    assert response.status_code == 200


def test_update_unknown_customer_returns_404(private_key, db):
    response = client.patch(
        f"/api/crm/customers/{UNKNOWN_ID}",
        json={"notes": "x"},
        headers=headers(private_key),
    )

    assert response.status_code == 404


# ---- delete ----


def test_delete_customer(private_key, db):
    response = client.delete(
        f"/api/crm/customers/{CUSTOMER_ID}", headers=headers(private_key)
    )

    assert response.status_code == 204
    assert response.content == b""
    assert [row["id"] for row in db.tables["customers"]] == [OTHER_ID]


def test_delete_unknown_customer_returns_404(private_key, db):
    response = client.delete(
        f"/api/crm/customers/{UNKNOWN_ID}", headers=headers(private_key)
    )

    assert response.status_code == 404


# ---- failures ----
def test_customer_with_orders_cannot_be_deleted(private_key, db):
    original_table = db.table

    def table(name):
        query = original_table(name)
        if name == "customers":

            def delete_blocked_by_orders():
                raise APIError(
                    {
                        "code": "23503",
                        "message": "foreign key violation",
                        "details": "",
                        "hint": "",
                    }
                )

            query.execute = delete_blocked_by_orders
        return query

    db.table = table

    response = client.delete(
        f"/api/crm/customers/{CUSTOMER_ID}", headers=headers(private_key)
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Customer has orders and cannot be deleted"


def test_database_failure_returns_generic_503(private_key, db):
    original_table = db.table
    calls = {"count": 0}

    def table(name):
        calls["count"] += 1
        query = original_table(name)
        if calls["count"] > 1:  # first call is the user's own profile lookup
            query.error = RuntimeError("connection refused")
        return query

    db.table = table

    response = client.get("/api/crm/customers", headers=headers(private_key))

    assert response.status_code == 503
    assert "connection refused" not in response.text
