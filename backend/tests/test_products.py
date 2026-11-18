import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.authorization import get_permissions_for_role
from tests.support import USER_ID, auth_header, make_token, set_erp_database

client = TestClient(app)

PRODUCT_ID = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
OTHER_ID = "dddddddd-dddd-4ddd-8ddd-dddddddddddd"
UNKNOWN_ID = "99999999-9999-4999-8999-999999999999"
NOW = "2026-10-28T10:00:00+00:00"


def make_product(
    id=PRODUCT_ID,
    sku="CAM-001",
    name="Camiseta básica",
    price=25000.5,
    stock=10,
    **extra,
):
    return {
        "id": id,
        "sku": sku,
        "name": name,
        "description": None,
        "price": price,
        "stock": stock,
        "min_stock": 2,
        "is_active": True,
        "created_at": NOW,
        "updated_at": NOW,
        **extra,
    }


@pytest.fixture
def db():
    return set_erp_database(
        "warehouse",
        [
            make_product(),
            make_product(OTHER_ID, "GOR-002", "Gorra azul", 18000, 0, is_active=False),
        ],
    )


def headers(private_key):
    return auth_header(make_token(private_key))


# ---- permissions ----


def test_permission_map():
    assert get_permissions_for_role("warehouse") == ["products:write"]
    assert get_permissions_for_role("seller") == ["orders:create"]
    assert get_permissions_for_role("pending") == []
    assert get_permissions_for_role("something-else") == []


@pytest.mark.parametrize(
    ("role", "expected"),
    [
        ("pending", 403),
        ("seller", 200),
        ("warehouse", 200),
        ("manager", 200),
        ("admin", 200),
    ],
)
def test_reading_products_follows_erp_access(private_key, role, expected):
    set_erp_database(role, [make_product()])

    response = client.get("/api/erp/products", headers=headers(private_key))

    assert response.status_code == expected
    if expected == 403:
        assert "Camiseta" not in response.text


@pytest.mark.parametrize(
    ("role", "expected"),
    [("seller", 403), ("warehouse", 201), ("manager", 201), ("admin", 201)],
)
def test_creating_products_needs_write_permission(private_key, role, expected):
    set_erp_database(role, [])

    response = client.post(
        "/api/erp/products",
        json={"sku": "NEW-1", "name": "Producto nuevo", "price": "10.00"},
        headers=headers(private_key),
    )

    assert response.status_code == expected


def test_seller_cannot_change_or_adjust_products(private_key):
    database = set_erp_database("seller", [make_product()])

    patch = client.patch(
        f"/api/erp/products/{PRODUCT_ID}",
        json={"price": "1.00"},
        headers=headers(private_key),
    )
    stock = client.post(
        f"/api/erp/products/{PRODUCT_ID}/stock",
        json={"delta": 5, "reason": "restock"},
        headers=headers(private_key),
    )

    assert patch.status_code == 403
    assert stock.status_code == 403
    assert database.tables["products"][0]["stock"] == 10
    assert database.tables["products"][0]["price"] == 25000.5
    assert database.tables["stock_movements"] == []


def test_products_require_authentication(private_key, db):
    assert client.get("/api/erp/products").status_code == 401
    assert client.post("/api/erp/products", json={}).status_code == 401
    assert (
        client.post(f"/api/erp/products/{PRODUCT_ID}/stock", json={}).status_code == 401
    )


# ---- list ----


def test_list_hides_inactive_products_by_default(private_key, db):
    body = client.get("/api/erp/products", headers=headers(private_key)).json()

    assert body["total"] == 1
    assert [p["sku"] for p in body["items"]] == ["CAM-001"]


def test_list_can_include_inactive_products(private_key, db):
    body = client.get(
        "/api/erp/products",
        params={"include_inactive": "true"},
        headers=headers(private_key),
    ).json()

    assert body["total"] == 2


def test_price_is_returned_as_text_with_two_decimals(private_key, db):
    item = client.get("/api/erp/products", headers=headers(private_key)).json()[
        "items"
    ][0]

    assert item["price"] == "25000.50"
    assert item["stock"] == 10


def test_search_by_name_and_sku(private_key, db):
    for term, expected in [("camis", 1), ("cam-0", 1), ("gorra", 0), ("zzz", 0)]:
        response = client.get(
            "/api/erp/products", params={"search": term}, headers=headers(private_key)
        )
        assert response.json()["total"] == expected, term


def test_search_special_characters_cannot_break_the_filter(private_key, db):
    response = client.get(
        "/api/erp/products",
        params={"search": "x),sku.ilike.%,name.eq.("},
        headers=headers(private_key),
    )

    assert response.status_code == 200


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"offset": -1}])
def test_list_rejects_invalid_parameters(private_key, db, params):
    assert (
        client.get(
            "/api/erp/products", params=params, headers=headers(private_key)
        ).status_code
        == 422
    )


# ---- create ----


def test_create_product(private_key, db):
    response = client.post(
        "/api/erp/products",
        json={
            "sku": " pan-100 ",
            "name": "  Pantalón  ",
            "description": "Jean azul",
            "price": "89900.00",
            "min_stock": 3,
        },
        headers=headers(private_key),
    )

    body = response.json()
    assert response.status_code == 201
    assert body["sku"] == "PAN-100"
    assert body["name"] == "Pantalón"
    assert body["price"] == "89900.00"
    assert body["stock"] == 0
    assert body["is_active"] is True
    assert db.tables["products"][-1]["created_by"] == USER_ID


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"sku": "A", "name": "Producto", "price": "1"},
        {"sku": "BAD SKU!", "name": "Producto", "price": "1"},
        {"sku": "OK-1", "name": "P", "price": "1"},
        {"sku": "OK-1", "name": "Producto", "price": "-1"},
        {"sku": "OK-1", "name": "Producto", "price": "abc"},
        {"sku": "OK-1", "name": "Producto", "price": "1.234"},
        {"sku": "OK-1", "name": "Producto", "price": "99999999999"},
        {"sku": "OK-1", "name": "Producto", "price": "1", "min_stock": -1},
        {"sku": "OK-1", "name": "Producto", "price": "1", "description": "x" * 1001},
        {"sku": "OK-1", "name": "Producto", "price": "1", "stock": 500},
        {"sku": "OK-1", "name": "Producto", "price": "1", "id": PRODUCT_ID},
    ],
)
def test_create_rejects_invalid_data(private_key, db, payload):
    response = client.post(
        "/api/erp/products", json=payload, headers=headers(private_key)
    )

    assert response.status_code == 422
    assert len(db.tables["products"]) == 2


def test_create_duplicate_sku_returns_409(private_key, db):
    response = client.post(
        "/api/erp/products",
        json={"sku": "cam-001", "name": "Otra camiseta", "price": "1"},
        headers=headers(private_key),
    )

    assert response.status_code == 409
    assert len(db.tables["products"]) == 2


# ---- read one ----


def test_get_product(private_key, db):
    response = client.get(
        f"/api/erp/products/{PRODUCT_ID}", headers=headers(private_key)
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Camiseta básica"


def test_get_unknown_product_returns_404(private_key, db):
    assert (
        client.get(
            f"/api/erp/products/{UNKNOWN_ID}", headers=headers(private_key)
        ).status_code
        == 404
    )


def test_product_id_must_be_a_uuid(private_key, db):
    assert (
        client.get("/api/erp/products/nope", headers=headers(private_key)).status_code
        == 422
    )


# ---- update ----


def test_update_changes_only_sent_fields(private_key, db):
    response = client.patch(
        f"/api/erp/products/{PRODUCT_ID}",
        json={"price": "27000", "is_active": False},
        headers=headers(private_key),
    )

    body = response.json()
    assert response.status_code == 200
    assert body["price"] == "27000.00"
    assert body["is_active"] is False
    assert body["name"] == "Camiseta básica"
    assert body["stock"] == 10


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"name": None},
        {"price": None},
        {"sku": ""},
        {"price": "-5"},
        {"stock": 999},
        {"id": OTHER_ID},
    ],
)
def test_update_rejects_invalid_data(private_key, db, payload):
    response = client.patch(
        f"/api/erp/products/{PRODUCT_ID}", json=payload, headers=headers(private_key)
    )

    assert response.status_code == 422
    assert db.tables["products"][0]["stock"] == 10


def test_update_to_an_existing_sku_returns_409(private_key, db):
    response = client.patch(
        f"/api/erp/products/{PRODUCT_ID}",
        json={"sku": "gor-002"},
        headers=headers(private_key),
    )

    assert response.status_code == 409


def test_update_unknown_product_returns_404(private_key, db):
    response = client.patch(
        f"/api/erp/products/{UNKNOWN_ID}",
        json={"name": "Nuevo nombre"},
        headers=headers(private_key),
    )

    assert response.status_code == 404


# ---- stock adjustments ----


def test_adjust_stock_adds_and_records_the_movement(private_key, db):
    response = client.post(
        f"/api/erp/products/{PRODUCT_ID}/stock",
        json={"delta": 5, "reason": "restock"},
        headers=headers(private_key),
    )

    assert response.status_code == 200
    assert response.json()["stock"] == 15
    assert db.tables["stock_movements"] == [
        {
            "product_id": PRODUCT_ID,
            "delta": 5,
            "reason": "restock",
            "created_by": USER_ID,
        }
    ]


def test_adjust_stock_can_remove_units(private_key, db):
    response = client.post(
        f"/api/erp/products/{PRODUCT_ID}/stock",
        json={"delta": -10, "reason": "damage"},
        headers=headers(private_key),
    )

    assert response.status_code == 200
    assert response.json()["stock"] == 0


def test_stock_cannot_go_negative(private_key, db):
    response = client.post(
        f"/api/erp/products/{PRODUCT_ID}/stock",
        json={"delta": -11, "reason": "damage"},
        headers=headers(private_key),
    )

    assert response.status_code == 409
    assert db.tables["products"][0]["stock"] == 10
    assert db.tables["stock_movements"] == []


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"delta": 0, "reason": "restock"},
        {"delta": 1_000_001, "reason": "restock"},
        {"delta": -1_000_001, "reason": "damage"},
        {"delta": 1.5, "reason": "restock"},
        {"delta": "five", "reason": "restock"},
        {"delta": 5},
        {"delta": 5, "reason": "gift"},
        {"delta": 5, "reason": "sale"},
        {"delta": 5, "reason": "restock", "stock": 1000},
    ],
)
def test_adjust_stock_rejects_invalid_data(private_key, db, payload):
    response = client.post(
        f"/api/erp/products/{PRODUCT_ID}/stock",
        json=payload,
        headers=headers(private_key),
    )

    assert response.status_code == 422
    assert db.tables["products"][0]["stock"] == 10


def test_adjust_stock_of_unknown_product_returns_404(private_key, db):
    response = client.post(
        f"/api/erp/products/{UNKNOWN_ID}/stock",
        json={"delta": 1, "reason": "restock"},
        headers=headers(private_key),
    )

    assert response.status_code == 404


# ---- failures ----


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

    response = client.get("/api/erp/products", headers=headers(private_key))

    assert response.status_code == 503
    assert "connection refused" not in response.text


def test_stock_adjustment_failure_returns_generic_503(private_key, db):
    def broken_rpc(name, params):
        raise RuntimeError("connection refused")

    db.rpc = broken_rpc

    response = client.post(
        f"/api/erp/products/{PRODUCT_ID}/stock",
        json={"delta": 1, "reason": "restock"},
        headers=headers(private_key),
    )

    assert response.status_code == 503
    assert "connection refused" not in response.text
