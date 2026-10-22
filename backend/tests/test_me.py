import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient

from app.api.deps import get_db_admin
from app.main import app

client = TestClient(app)

USER_ID = "12e2e3f0-7568-43fd-b3f0-0798dd32a489"
ISSUER = "https://test-project.supabase.co/auth/v1"


class FakeResponse:
    def __init__(self, data):
        self.data = data


class FakeQuery:
    def __init__(self, rows=None, error: Exception | None = None):
        self.rows = rows if rows is not None else []
        self.error = error

    def select(self, *args, **kwargs):
        return self

    def eq(self, *args, **kwargs):
        return self

    def limit(self, *args, **kwargs):
        return self

    def execute(self):
        if self.error:
            raise self.error
        return FakeResponse(self.rows)


class FakeSupabaseClient:
    def __init__(self, rows=None, error: Exception | None = None):
        self.rows = rows
        self.error = error

    def table(self, name: str):
        return FakeQuery(self.rows, self.error)


class FakeSigningKey:
    def __init__(self, key):
        self.key = key


class FakeJWKClient:
    """Stands in for Supabase's JWKS endpoint: trusts exactly one public key."""

    def __init__(self, public_key):
        self.public_key = public_key

    def get_signing_key_from_jwt(self, token):
        return FakeSigningKey(self.public_key)


@pytest.fixture
def private_key(monkeypatch):
    key = ec.generate_private_key(ec.SECP256R1())
    monkeypatch.setattr(
        "app.core.security._get_jwks_client",
        lambda url: FakeJWKClient(key.public_key()),
    )
    return key


@pytest.fixture(autouse=True)
def default_profile():
    profile = {"full_name": "Ana Pérez", "role": "pending"}
    app.dependency_overrides[get_db_admin] = lambda: FakeSupabaseClient(rows=[profile])
    yield
    app.dependency_overrides.clear()


def make_token(key, algorithm="ES256", **overrides):
    payload = {
        "sub": USER_ID,
        "aud": "authenticated",
        "iss": ISSUER,
        "exp": int(time.time()) + 3600,
        "email": "ana@example.com",
        "role": "authenticated",
    }
    payload.update(overrides)
    return jwt.encode(payload, key, algorithm=algorithm)


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_me_returns_profile_for_valid_token(private_key):
    response = client.get("/api/me", headers=auth_header(make_token(private_key)))

    assert response.status_code == 200
    assert response.json() == {
        "id": USER_ID,
        "email": "ana@example.com",
        "full_name": "Ana Pérez",
        "role": "pending",
    }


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
    app.dependency_overrides[get_db_admin] = lambda: FakeSupabaseClient(rows=[])

    response = client.get("/api/me", headers=auth_header(make_token(private_key)))

    assert response.status_code == 403


def test_me_returns_503_when_database_fails(private_key):
    app.dependency_overrides[get_db_admin] = lambda: FakeSupabaseClient(
        error=RuntimeError("connection refused")
    )

    response = client.get("/api/me", headers=auth_header(make_token(private_key)))

    assert response.status_code == 503
    assert "connection refused" not in response.text
