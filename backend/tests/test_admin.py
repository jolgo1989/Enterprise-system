import pytest
from fastapi.testclient import TestClient

from app.main import app
from tests.support import (
    USER_ID,
    auth_header,
    make_token,
    set_admin_database,
)

client = TestClient(app)

OTHER_ID = "7b0f2c1e-1111-4222-8333-444455556666"
UNKNOWN_ID = "99999999-9999-4999-8999-999999999999"


def make_profiles(admin_role="admin"):
    return [
        {"id": USER_ID, "full_name": "Ana Pérez", "role": admin_role},
        {"id": OTHER_ID, "full_name": "Luis Gómez", "role": "pending"},
    ]


EMAILS = {USER_ID: "ana@example.com", OTHER_ID: "luis@example.com"}


@pytest.fixture
def admin_db():
    return set_admin_database(make_profiles(), EMAILS)


def headers(private_key):
    return auth_header(make_token(private_key))


# ---- GET /api/admin/users ----


def test_admin_can_list_users_with_emails(private_key, admin_db):
    response = client.get("/api/admin/users", headers=headers(private_key))

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": USER_ID,
            "email": "ana@example.com",
            "full_name": "Ana Pérez",
            "role": "admin",
        },
        {
            "id": OTHER_ID,
            "email": "luis@example.com",
            "full_name": "Luis Gómez",
            "role": "pending",
        },
    ]


@pytest.mark.parametrize("role", ["pending", "seller", "warehouse", "manager"])
def test_non_admin_cannot_list_users(private_key, role):
    set_admin_database(make_profiles(admin_role=role), EMAILS)

    response = client.get("/api/admin/users", headers=headers(private_key))

    assert response.status_code == 403
    assert "luis@example.com" not in response.text


def test_listing_requires_authentication(private_key, admin_db):
    assert client.get("/api/admin/users").status_code == 401


def test_listing_returns_503_when_database_fails(private_key):
    # The admin check passes (separate fake would be needed), so fail only the listing.
    db = set_admin_database(make_profiles(), EMAILS)
    original = db.auth.admin.list_users

    def broken(*args, **kwargs):
        raise RuntimeError("connection refused")

    db.auth.admin.list_users = broken

    response = client.get("/api/admin/users", headers=headers(private_key))

    db.auth.admin.list_users = original
    assert response.status_code == 503
    assert "connection refused" not in response.text


# ---- PATCH /api/admin/users/{id}/role ----


def test_admin_can_change_another_users_role(private_key, admin_db):
    response = client.patch(
        f"/api/admin/users/{OTHER_ID}/role",
        json={"role": "seller"},
        headers=headers(private_key),
    )

    assert response.status_code == 200
    assert response.json() == {
        "id": OTHER_ID,
        "email": "luis@example.com",
        "full_name": "Luis Gómez",
        "role": "seller",
    }
    assert admin_db.rows[1]["role"] == "seller"


def test_admin_cannot_change_own_role(private_key, admin_db):
    response = client.patch(
        f"/api/admin/users/{USER_ID}/role",
        json={"role": "pending"},
        headers=headers(private_key),
    )

    assert response.status_code == 400
    assert admin_db.rows[0]["role"] == "admin"


@pytest.mark.parametrize("role", ["pending", "seller", "warehouse", "manager"])
def test_non_admin_cannot_change_roles(private_key, role):
    db = set_admin_database(make_profiles(admin_role=role), EMAILS)

    response = client.patch(
        f"/api/admin/users/{OTHER_ID}/role",
        json={"role": "admin"},
        headers=headers(private_key),
    )

    assert response.status_code == 403
    assert db.rows[1]["role"] == "pending"


def test_changing_role_requires_authentication(private_key, admin_db):
    response = client.patch(
        f"/api/admin/users/{OTHER_ID}/role", json={"role": "seller"}
    )

    assert response.status_code == 401


@pytest.mark.parametrize("bad_role", ["superuser", "", "ADMIN", None, 5])
def test_invalid_role_is_rejected(private_key, admin_db, bad_role):
    response = client.patch(
        f"/api/admin/users/{OTHER_ID}/role",
        json={"role": bad_role},
        headers=headers(private_key),
    )

    assert response.status_code == 422
    assert admin_db.rows[1]["role"] == "pending"


def test_extra_fields_are_rejected(private_key, admin_db):
    response = client.patch(
        f"/api/admin/users/{OTHER_ID}/role",
        json={"role": "seller", "full_name": "Hacked"},
        headers=headers(private_key),
    )

    assert response.status_code == 422
    assert admin_db.rows[1]["full_name"] == "Luis Gómez"


def test_user_id_must_be_a_uuid(private_key, admin_db):
    response = client.patch(
        "/api/admin/users/not-a-uuid/role",
        json={"role": "seller"},
        headers=headers(private_key),
    )

    assert response.status_code == 422


def test_unknown_user_returns_404(private_key, admin_db):
    response = client.patch(
        f"/api/admin/users/{UNKNOWN_ID}/role",
        json={"role": "seller"},
        headers=headers(private_key),
    )

    assert response.status_code == 404


def test_role_change_returns_503_when_database_fails(private_key):
    # Admin check needs a working profile lookup, so break only the update path.
    db = set_admin_database(make_profiles(), EMAILS)
    original_table = db.table
    state = {"calls": 0}

    def table(name):
        state["calls"] += 1
        query = original_table(name)
        if state["calls"] > 1:  # first call is the admin's own profile lookup
            query.error = RuntimeError("connection refused")
        return query

    db.table = table

    response = client.patch(
        f"/api/admin/users/{OTHER_ID}/role",
        json={"role": "seller"},
        headers=headers(private_key),
    )

    assert response.status_code == 503
    assert "connection refused" not in response.text
