import pytest
from fastapi.testclient import TestClient

from app.main import app
from tests.support import USER_ID, auth_header, make_token, set_orders_database

client = TestClient(app)

CUSTOMER_ID = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
P1 = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
P2 = "dddddddd-dddd-4ddd-8ddd-dddddddddddd"
P_INACTIVE = "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee"
UNKNOWN = "99999999-9999-4999-8999-999999999999"
NOW = "2026-10-29T10:00:00+00:00"


def make_customer():
    return {"id": CUSTOMER_ID, "full_name": "Marta Ruiz", "email": "marta@example.com"}


def make_product(id, sku, name, price, stock, is_active=True):
    return {
        "id": id,
        "sku": sku,
        "name": name,
        "price": price,
        "stock": stock,
        "min_stock": 0,
        "is_active": is_active,
    }


def seed(role="seller"):
    return set_orders_database(
        role,
        customers=[make_customer()],
        products=[
            make_product(P1, "CAM-1", "Camiseta", 25000.5, 10),
            make_product(P2, "GOR-2", "Gorra", 18000, 3),
            make_product(P_INACTIVE, "OLD-3", "Vieja", 1000, 9, is_active=False),
        ],
    )


@pytest.fixture
def db():
    return seed("seller")


def headers(private_key):
    return auth_header(make_token(private_key))


def order_body(items=None, **extra):
    return {
        "customer_id": CUSTOMER_ID,
        "items": items if items is not None else [{"product_id": P1, "quantity": 2}],
        **extra,
    }


def stock_of(db, product_id):
    return next(p for p in db.tables["products"] if p["id"] == product_id)["stock"]


# ---- permissions ----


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
def test_viewing_orders_follows_erp_access(private_key, role, expected):
    seed(role)

    assert (
        client.get("/api/erp/orders", headers=headers(private_key)).status_code
        == expected
    )


@pytest.mark.parametrize(
    ("role", "expected"),
    [
        ("pending", 403),
        ("warehouse", 403),
        ("seller", 201),
        ("manager", 201),
        ("admin", 201),
    ],
)
def test_creating_orders_needs_the_create_permission(private_key, role, expected):
    database = seed(role)

    response = client.post(
        "/api/erp/orders", json=order_body(), headers=headers(private_key)
    )

    assert response.status_code == expected
    if expected == 403:
        assert database.tables["orders"] == []
        assert stock_of(database, P1) == 10


def _create_order(private_key):
    return client.post(
        "/api/erp/orders", json=order_body(), headers=headers(private_key)
    ).json()["id"]


@pytest.mark.parametrize(
    ("role", "expected"),
    [("seller", 403), ("warehouse", 403), ("manager", 200), ("admin", 200)],
)
def test_cancelling_orders_needs_the_cancel_permission(private_key, role, expected):
    database = seed("manager")
    order_id = _create_order(private_key)
    # Same order, but the user now has another role.
    database.tables["profiles"][0]["role"] = role

    response = client.post(
        f"/api/erp/orders/{order_id}/cancel", headers=headers(private_key)
    )

    assert response.status_code == expected
    expected_stock = 10 if expected == 200 else 8
    assert stock_of(database, P1) == expected_stock


def test_orders_require_authentication(private_key, db):
    assert client.get("/api/erp/orders").status_code == 401
    assert client.post("/api/erp/orders", json={}).status_code == 401
    assert client.post(f"/api/erp/orders/{P1}/cancel").status_code == 401


# ---- create ----


def test_create_order_decreases_stock_and_totals(private_key, db):
    response = client.post(
        "/api/erp/orders",
        json=order_body(
            [{"product_id": P1, "quantity": 2}, {"product_id": P2, "quantity": 1}],
            notes="  Entregar el lunes  ",
        ),
        headers=headers(private_key),
    )

    body = response.json()
    assert response.status_code == 201
    assert body["status"] == "completed"
    assert body["total"] == "68001.00"
    assert body["notes"] == "Entregar el lunes"
    assert body["customer"]["full_name"] == "Marta Ruiz"
    assert [item["sku"] for item in body["items"]] == ["CAM-1", "GOR-2"]
    assert body["items"][0]["unit_price"] == "25000.50"
    assert body["items"][0]["line_total"] == "50001.00"
    assert stock_of(db, P1) == 8
    assert stock_of(db, P2) == 2


def test_create_order_records_sale_movements(private_key, db):
    client.post("/api/erp/orders", json=order_body(), headers=headers(private_key))

    assert db.tables["stock_movements"] == [
        {"product_id": P1, "delta": -2, "reason": "sale", "created_by": USER_ID}
    ]


def test_the_client_cannot_set_prices(private_key, db):
    response = client.post(
        "/api/erp/orders",
        json=order_body([{"product_id": P1, "quantity": 1, "unit_price": "1.00"}]),
        headers=headers(private_key),
    )

    assert response.status_code == 422
    assert db.tables["orders"] == []


def test_price_is_taken_from_the_database(private_key, db):
    response = client.post(
        "/api/erp/orders",
        json=order_body([{"product_id": P1, "quantity": 1}]),
        headers=headers(private_key),
    )

    assert response.json()["items"][0]["unit_price"] == "25000.50"


def test_order_is_all_or_nothing(private_key, db):
    response = client.post(
        "/api/erp/orders",
        json=order_body(
            [{"product_id": P1, "quantity": 1}, {"product_id": P2, "quantity": 5}]
        ),
        headers=headers(private_key),
    )

    assert response.status_code == 409
    assert "GOR-2" in response.json()["detail"]
    assert stock_of(db, P1) == 10
    assert stock_of(db, P2) == 3
    assert db.tables["orders"] == []
    assert db.tables["stock_movements"] == []


def test_inactive_product_is_rejected(private_key, db):
    response = client.post(
        "/api/erp/orders",
        json=order_body([{"product_id": P_INACTIVE, "quantity": 1}]),
        headers=headers(private_key),
    )

    assert response.status_code == 409
    assert "OLD-3" in response.json()["detail"]


def test_unknown_product_and_customer_are_rejected(private_key, db):
    product = client.post(
        "/api/erp/orders",
        json=order_body([{"product_id": UNKNOWN, "quantity": 1}]),
        headers=headers(private_key),
    )
    customer = client.post(
        "/api/erp/orders",
        json=order_body(customer_id=UNKNOWN),
        headers=headers(private_key),
    )

    assert product.status_code == 422
    assert customer.status_code == 422
    assert db.tables["orders"] == []


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"customer_id": CUSTOMER_ID},
        {"customer_id": CUSTOMER_ID, "items": []},
        {"customer_id": "nope", "items": [{"product_id": P1, "quantity": 1}]},
        {"customer_id": CUSTOMER_ID, "items": [{"product_id": "nope", "quantity": 1}]},
        {"customer_id": CUSTOMER_ID, "items": [{"product_id": P1, "quantity": 0}]},
        {"customer_id": CUSTOMER_ID, "items": [{"product_id": P1, "quantity": -1}]},
        {"customer_id": CUSTOMER_ID, "items": [{"product_id": P1, "quantity": 10_001}]},
        {"customer_id": CUSTOMER_ID, "items": [{"product_id": P1, "quantity": 1.5}]},
        {"customer_id": CUSTOMER_ID, "items": [{"product_id": P1, "quantity": 1}] * 2},
        {
            "customer_id": CUSTOMER_ID,
            "items": [{"product_id": str(i), "quantity": 1} for i in range(51)],
        },
        {
            "customer_id": CUSTOMER_ID,
            "items": [{"product_id": P1, "quantity": 1}],
            "notes": "x" * 501,
        },
        {
            "customer_id": CUSTOMER_ID,
            "items": [{"product_id": P1, "quantity": 1}],
            "total": "1",
        },
        {
            "customer_id": CUSTOMER_ID,
            "items": [{"product_id": P1, "quantity": 1}],
            "status": "cancelled",
        },
    ],
)
def test_create_rejects_invalid_data(private_key, db, payload):
    response = client.post(
        "/api/erp/orders", json=payload, headers=headers(private_key)
    )

    assert response.status_code == 422
    assert db.tables["orders"] == []
    assert stock_of(db, P1) == 10


def test_blank_notes_become_empty(private_key, db):
    response = client.post(
        "/api/erp/orders", json=order_body(notes="   "), headers=headers(private_key)
    )

    assert response.status_code == 201
    assert response.json()["notes"] is None


def test_the_last_units_can_be_sold(private_key, db):
    response = client.post(
        "/api/erp/orders",
        json=order_body([{"product_id": P2, "quantity": 3}]),
        headers=headers(private_key),
    )

    assert response.status_code == 201
    assert stock_of(db, P2) == 0


# ---- list and read ----


def test_list_and_read_orders(private_key, db):
    order_id = _create_order(private_key)

    listing = client.get("/api/erp/orders", headers=headers(private_key)).json()
    detail = client.get(f"/api/erp/orders/{order_id}", headers=headers(private_key))

    assert listing["total"] == 1
    assert listing["items"][0]["customer_name"] == "Marta Ruiz"
    assert listing["items"][0]["total"] == "50001.00"
    assert detail.status_code == 200
    assert detail.json()["id"] == order_id


def test_filter_orders_by_status(private_key, db):
    order_id = _create_order(private_key)
    seed_manager = db.tables["profiles"][0]
    seed_manager["role"] = "manager"
    client.post(f"/api/erp/orders/{order_id}/cancel", headers=headers(private_key))

    completed = client.get(
        "/api/erp/orders", params={"status": "completed"}, headers=headers(private_key)
    ).json()
    cancelled = client.get(
        "/api/erp/orders", params={"status": "cancelled"}, headers=headers(private_key)
    ).json()

    assert completed["total"] == 0
    assert cancelled["total"] == 1


def test_filter_orders_by_customer(private_key):
    other = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
    database = set_orders_database(
        "seller",
        customers=[
            make_customer(),
            {"id": other, "full_name": "Luis Gómez", "email": None},
        ],
        products=[make_product(P1, "CAM-1", "Camiseta", 25000.5, 10)],
    )
    for customer in (CUSTOMER_ID, CUSTOMER_ID, other):
        client.post(
            "/api/erp/orders",
            json=order_body(
                customer_id=customer, items=[{"product_id": P1, "quantity": 1}]
            ),
            headers=headers(private_key),
        )
    assert len(database.tables["orders"]) == 3

    mine = client.get(
        "/api/erp/orders",
        params={"customer_id": CUSTOMER_ID},
        headers=headers(private_key),
    ).json()
    others = client.get(
        "/api/erp/orders", params={"customer_id": other}, headers=headers(private_key)
    ).json()
    nobody = client.get(
        "/api/erp/orders", params={"customer_id": UNKNOWN}, headers=headers(private_key)
    ).json()
    everyone = client.get("/api/erp/orders", headers=headers(private_key)).json()

    assert mine["total"] == 2 and {o["customer_name"] for o in mine["items"]} == {
        "Marta Ruiz"
    }
    assert others["total"] == 1 and others["items"][0]["customer_name"] == "Luis Gómez"
    assert nobody["total"] == 0
    assert everyone["total"] == 3


@pytest.mark.parametrize("params", [{"customer_id": "nope"}, {"customer_id": "123"}])
def test_list_rejects_an_invalid_customer_id(private_key, db, params):
    assert (
        client.get(
            "/api/erp/orders", params=params, headers=headers(private_key)
        ).status_code
        == 422
    )


@pytest.mark.parametrize(
    "params", [{"status": "unknown"}, {"limit": 0}, {"limit": 101}, {"offset": -1}]
)
def test_list_rejects_invalid_parameters(private_key, db, params):
    assert (
        client.get(
            "/api/erp/orders", params=params, headers=headers(private_key)
        ).status_code
        == 422
    )


def test_unknown_order_returns_404(private_key, db):
    assert (
        client.get(
            f"/api/erp/orders/{UNKNOWN}", headers=headers(private_key)
        ).status_code
        == 404
    )
    assert (
        client.get("/api/erp/orders/nope", headers=headers(private_key)).status_code
        == 422
    )


# ---- cancel ----


def test_cancel_returns_stock_and_records_movements(private_key):
    database = seed("manager")
    order_id = _create_order(private_key)

    response = client.post(
        f"/api/erp/orders/{order_id}/cancel", headers=headers(private_key)
    )

    body = response.json()
    assert response.status_code == 200
    assert body["status"] == "cancelled"
    assert body["cancelled_at"] is not None
    assert stock_of(database, P1) == 10
    assert database.tables["stock_movements"][-1] == {
        "product_id": P1,
        "delta": 2,
        "reason": "return",
        "created_by": USER_ID,
    }


def test_cancelling_twice_is_rejected_and_does_not_restock_twice(private_key):
    database = seed("manager")
    order_id = _create_order(private_key)
    client.post(f"/api/erp/orders/{order_id}/cancel", headers=headers(private_key))

    again = client.post(
        f"/api/erp/orders/{order_id}/cancel", headers=headers(private_key)
    )

    assert again.status_code == 409
    assert stock_of(database, P1) == 10


def test_cancel_unknown_order_returns_404(private_key):
    seed("manager")

    response = client.post(
        f"/api/erp/orders/{UNKNOWN}/cancel", headers=headers(private_key)
    )

    assert response.status_code == 404


# ---- failures ----


def test_database_failure_returns_generic_503(private_key, db):
    def broken_rpc(name, params):
        raise RuntimeError("connection refused")

    db.rpc = broken_rpc

    response = client.post(
        "/api/erp/orders", json=order_body(), headers=headers(private_key)
    )

    assert response.status_code == 503
    assert "connection refused" not in response.text


def test_listing_failure_returns_generic_503(private_key, db):
    original_table = db.table
    calls = {"count": 0}

    def table(name):
        calls["count"] += 1
        query = original_table(name)
        if calls["count"] > 1:  # first call is the user's own profile lookup
            query.error = RuntimeError("connection refused")
        return query

    db.table = table

    response = client.get("/api/erp/orders", headers=headers(private_key))

    assert response.status_code == 503
    assert "connection refused" not in response.text
