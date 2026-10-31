import time

import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient

from app.main import app
from tests.support import (
    USER_ID,
    FakeSupabaseClient,
    auth_header,
    make_token,
    set_database,
    set_profile,
)

client = TestClient(app)


@pytest.fixture(autouse=True)
def default_profile():
    set_profile("pending")


def test_me_returns_profile_for_valid_token(private_key):
    response = client.get("/api/me", headers=auth_header(make_token(private_key)))

    assert response.status_code == 200
    assert response.json() == {
        "id": USER_ID,
        "email": "ana@example.com",
        "full_name": "Ana Pérez",
        "role": "pending",
        "modules": [],
        "permissions": [],
    }


def test_me_lists_the_modules_of_the_role(private_key):
    set_profile("manager")

    response = client.get("/api/me", headers=auth_header(make_token(private_key)))

    assert response.status_code == 200
    assert response.json()["modules"] == ["crm", "erp", "bi"]


def test_me_lists_the_permissions_of_the_role(private_key):
    set_profile("warehouse")

    response = client.get("/api/me", headers=auth_header(make_token(private_key)))

    assert response.json()["permissions"] == ["products:write"]


def test_me_lists_seller_permissions(private_key):
    set_profile("seller")

    response = client.get("/api/me", headers=auth_header(make_token(private_key)))

    assert response.json()["permissions"] == ["orders:create"]


def test_me_requires_a_token(private_key):
    response = client.get("/api/me")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_me_rejects_expired_token(private_key):
    token = make_token(private_key, exp=int(time.time()) - 10)

    response = client.get("/api/me", headers=auth_header(token))

    assert response.status_code == 401


def test_me_rejects_wrong_audience(private_key):
    token = make_token(private_key, aud="another-audience")

    response = client.get("/api/me", headers=auth_header(token))

    assert response.status_code == 401


def test_me_rejects_wrong_issuer(private_key):
    token = make_token(private_key, iss="https://evil.example/auth/v1")

    response = client.get("/api/me", headers=auth_header(token))

    assert response.status_code == 401


def test_me_rejects_token_signed_with_another_key(private_key):
    attacker_key = ec.generate_private_key(ec.SECP256R1())

    response = client.get("/api/me", headers=auth_header(make_token(attacker_key)))

    assert response.status_code == 401


def test_me_rejects_symmetric_algorithm(private_key):
    token = make_token("a-shared-secret-of-at-least-32-bytes!!", algorithm="HS256")

    response = client.get("/api/me", headers=auth_header(token))

    assert response.status_code == 401


def test_me_rejects_garbage_token(private_key):
    response = client.get("/api/me", headers=auth_header("not-a-token"))

    assert response.status_code == 401


def test_me_returns_403_when_profile_is_missing(private_key):
    set_database(FakeSupabaseClient(rows=[]))

    response = client.get("/api/me", headers=auth_header(make_token(private_key)))

    assert response.status_code == 403


def test_me_returns_503_when_database_fails(private_key):
    set_database(FakeSupabaseClient(error=RuntimeError("connection refused")))

    response = client.get("/api/me", headers=auth_header(make_token(private_key)))

    assert response.status_code == 503
    assert "connection refused" not in response.text
