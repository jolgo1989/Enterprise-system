import pytest
from fastapi.testclient import TestClient

from app.main import app
from tests.support import auth_header, make_token, set_dashboard_database

client = TestClient(app)

# What the database function returns: every number, for every role (the backend filters).
SUMMARY = {
    "customers": 12,
    "active_products": 30,
    "low_stock_products": 4,
    "orders_today": 3,
    "revenue_today": "150000.5",
    "revenue_week": "980000.00",
}

# Which blocks each role must receive. This follows the modules of the role.
EXPECTED_BLOCKS = {
    "pending": set(),
    "seller": {"crm", "erp"},
    "warehouse": {"erp"},
    "manager": {"crm", "erp", "bi"},
    "admin": {"crm", "erp", "bi"},
}


def headers(private_key):
    return auth_header(make_token(private_key))


@pytest.mark.parametrize(("role", "blocks"), EXPECTED_BLOCKS.items())
def test_each_role_only_gets_the_blocks_of_its_modules(private_key, role, blocks):
    set_dashboard_database(role, SUMMARY)

    response = client.get("/api/dashboard/summary", headers=headers(private_key))

    assert response.status_code == 200
    assert set(response.json()) == blocks


@pytest.mark.parametrize("role", ["pending", "seller", "warehouse"])
def test_money_never_reaches_roles_without_bi(private_key, role):
    set_dashboard_database(role, SUMMARY)

    text = client.get("/api/dashboard/summary", headers=headers(private_key)).text

    assert "revenue" not in text
    assert "150000" not in text


def test_a_pending_user_gets_nothing_and_the_database_is_not_asked(private_key):
    database = set_dashboard_database("pending", SUMMARY)

    response = client.get("/api/dashboard/summary", headers=headers(private_key))

    assert response.json() == {}
    assert database.tables["rpc_calls"] == []


def test_manager_sees_every_number(private_key):
    set_dashboard_database("manager", SUMMARY)

    body = client.get("/api/dashboard/summary", headers=headers(private_key)).json()

    assert body["crm"] == {"customers": 12}
    assert body["erp"] == {
        "active_products": 30,
        "low_stock_products": 4,
        "orders_today": 3,
    }
    assert body["bi"] == {"revenue_today": "150000.50", "revenue_week": "980000.00"}


def test_the_database_is_asked_once_in_the_store_time_zone(private_key):
    database = set_dashboard_database("manager", SUMMARY)

    client.get("/api/dashboard/summary", headers=headers(private_key))

    assert database.tables["rpc_calls"] == [
        ("dashboard_summary", {"p_timezone": "America/Bogota"})
    ]


def test_summary_requires_authentication():
    set_dashboard_database("manager", SUMMARY)

    assert client.get("/api/dashboard/summary").status_code == 401


def test_summary_is_read_only(private_key):
    set_dashboard_database("manager", SUMMARY)

    for method in (client.post, client.put, client.patch, client.delete):
        assert (
            method("/api/dashboard/summary", headers=headers(private_key)).status_code
            == 405
        )


def test_database_failure_returns_generic_503(private_key):
    database = set_dashboard_database("manager", SUMMARY)

    def broken_rpc(name, params):
        raise RuntimeError("connection refused")

    database.rpc = broken_rpc

    response = client.get("/api/dashboard/summary", headers=headers(private_key))

    assert response.status_code == 503
    assert "connection refused" not in response.text


def test_malformed_database_answer_returns_generic_503(private_key):
    set_dashboard_database("manager", {"customers": "many"})

    response = client.get("/api/dashboard/summary", headers=headers(private_key))

    assert response.status_code == 503
    assert "many" not in response.text
