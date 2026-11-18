import pytest
from fastapi.testclient import TestClient

from app.main import app
from tests.support import auth_header, make_token, set_bi_database

client = TestClient(app)

P1 = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
C1 = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"


def make_overview(**changes):
    """An answer shaped like the one the database function returns (money as text)."""
    overview = {
        "period": {"days": 30, "start": "2026-10-04", "end": "2026-11-02"},
        "kpis": {
            "revenue": "140001.00",
            "revenue_previous": "25000.5",
            "orders": 3,
            "orders_previous": 1,
            "average_ticket": "46667.00",
            "units_sold": 7,
            "units_restocked": 20,
            "cancelled_orders": 1,
            "new_customers": 1,
            "low_stock_products": 1,
            "inventory_value": "3235048.50",
        },
        "sales_by_day": [
            {"day": "2026-11-01", "orders": 1, "revenue": "18000.00"},
            {"day": "2026-11-02", "orders": 2, "revenue": "122001.00"},
        ],
        "top_products": [
            {
                "product_id": P1,
                "sku": "B-2",
                "name": "Gorra",
                "units": 5,
                "revenue": "90000.00",
            }
        ],
        "top_customers": [
            {
                "customer_id": C1,
                "full_name": "Luis Gómez",
                "orders": 2,
                "revenue": "72000.00",
            }
        ],
        "low_stock": [
            {"id": P1, "sku": "C-3", "name": "Bolso", "stock": 2, "min_stock": 5}
        ],
    }
    overview.update(changes)
    return overview


def headers(private_key):
    return auth_header(make_token(private_key))


@pytest.fixture
def db():
    return set_bi_database("manager", make_overview())


# ---- permissions ----


@pytest.mark.parametrize(
    ("role", "expected"),
    [
        ("pending", 403),
        ("seller", 403),
        ("warehouse", 403),
        ("manager", 200),
        ("admin", 200),
    ],
)
def test_only_manager_and_admin_see_bi(private_key, role, expected):
    database = set_bi_database(role, make_overview())

    response = client.get("/api/bi/overview", headers=headers(private_key))

    assert response.status_code == expected
    if expected == 403:
        assert database.tables["rpc_calls"] == []  # the database was never asked


def test_bi_requires_authentication(db):
    assert client.get("/api/bi/overview").status_code == 401


def test_bi_is_read_only(private_key, db):
    for method in (client.post, client.put, client.patch, client.delete):
        assert (
            method("/api/bi/overview", headers=headers(private_key)).status_code == 405
        )


# ---- period ----


def test_default_period_is_30_days_in_the_store_time_zone(private_key, db):
    client.get("/api/bi/overview", headers=headers(private_key))

    assert db.tables["rpc_calls"] == [
        ("bi_overview", {"p_days": 30, "p_timezone": "America/Bogota"})
    ]


@pytest.mark.parametrize("days", [1, 7, 90, 365])
def test_period_is_forwarded_to_the_database(private_key, db, days):
    client.get("/api/bi/overview", params={"days": days}, headers=headers(private_key))

    assert db.tables["rpc_calls"][0][1]["p_days"] == days


@pytest.mark.parametrize("days", [0, -1, 366, 1000, "abc", "7.5"])
def test_invalid_period_is_rejected_before_reaching_the_database(private_key, db, days):
    response = client.get(
        "/api/bi/overview", params={"days": days}, headers=headers(private_key)
    )

    assert response.status_code == 422
    assert db.tables["rpc_calls"] == []


# ---- response ----


def test_overview_returns_every_indicator(private_key, db):
    body = client.get("/api/bi/overview", headers=headers(private_key)).json()

    assert set(body) == {
        "period",
        "kpis",
        "sales_by_day",
        "top_products",
        "top_customers",
        "low_stock",
    }
    assert body["period"] == {"days": 30, "start": "2026-10-04", "end": "2026-11-02"}
    assert body["kpis"]["orders"] == 3
    assert body["kpis"]["units_sold"] == 7
    assert body["sales_by_day"][1] == {
        "day": "2026-11-02",
        "orders": 2,
        "revenue": "122001.00",
    }
    assert body["top_products"][0]["sku"] == "B-2"
    assert body["top_customers"][0]["full_name"] == "Luis Gómez"
    assert body["low_stock"][0] == {
        "id": P1,
        "sku": "C-3",
        "name": "Bolso",
        "stock": 2,
        "min_stock": 5,
    }


def test_money_is_always_text_with_two_decimals(private_key, db):
    kpis = client.get("/api/bi/overview", headers=headers(private_key)).json()["kpis"]

    assert kpis["revenue_previous"] == "25000.50"  # the database sent "25000.5"
    assert all(
        isinstance(kpis[name], str)
        for name in ("revenue", "average_ticket", "inventory_value")
    )


def test_an_empty_store_returns_zeros_and_empty_lists(private_key):
    empty = make_overview(
        sales_by_day=[], top_products=[], top_customers=[], low_stock=[]
    )
    empty["kpis"].update(revenue="0.00", orders=0, average_ticket="0.00", units_sold=0)
    set_bi_database("manager", empty)

    response = client.get("/api/bi/overview", headers=headers(private_key))

    assert response.status_code == 200
    assert response.json()["top_products"] == []
    assert response.json()["kpis"]["revenue"] == "0.00"


def test_the_answer_may_arrive_wrapped_in_a_list(private_key):
    set_bi_database("manager", [make_overview()])

    response = client.get("/api/bi/overview", headers=headers(private_key))

    assert response.status_code == 200


# ---- failures ----


def test_database_failure_returns_generic_503(private_key, db):
    # Only the BI call fails: the user's profile lookup still works.
    def broken_rpc(name, params):
        raise RuntimeError("connection refused")

    db.rpc = broken_rpc

    response = client.get("/api/bi/overview", headers=headers(private_key))

    assert response.status_code == 503
    assert response.json()["detail"] == "Database connection failed"
    assert "connection refused" not in response.text


def test_malformed_database_answer_returns_generic_503(private_key):
    set_bi_database("manager", make_overview(kpis={"revenue": "not a number"}))

    response = client.get("/api/bi/overview", headers=headers(private_key))

    assert response.status_code == 503
    assert "not a number" not in response.text
