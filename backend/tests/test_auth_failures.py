import jwt
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.db.supabase import get_supabase_admin_client
from app.main import app
from tests.support import auth_header, make_token

client = TestClient(app)


class UnreachableJwks:
    """A signing-key client that cannot download the keys (Supabase unreachable)."""

    def get_signing_key_from_jwt(self, token):
        raise jwt.PyJWKClientConnectionError(
            "could not download https://secret-host/jwks.json"
        )


def test_unreachable_signing_keys_return_503_not_401(private_key, monkeypatch):
    # A network problem must not look like "invalid token": the user would be logged out for nothing.
    monkeypatch.setattr(
        "app.core.security._get_jwks_client", lambda url: UnreachableJwks()
    )

    response = client.get("/api/me", headers=auth_header(make_token(private_key)))

    assert response.status_code == 503
    assert response.json()["detail"] == "Authentication service unavailable"
    assert "secret-host" not in response.text


def test_a_backend_without_supabase_url_returns_503(private_key, monkeypatch):
    monkeypatch.setattr(
        "app.core.security.get_settings",
        lambda: Settings(_env_file=None, supabase_url=""),
    )

    response = client.get("/api/me", headers=auth_header(make_token(private_key)))

    assert response.status_code == 503
    assert response.json()["detail"] == "Authentication service unavailable"


def test_a_backend_without_database_credentials_returns_503(monkeypatch):
    # The client is cached after its first use: clear it so the missing settings are noticed.
    get_supabase_admin_client.cache_clear()
    unconfigured = Settings(_env_file=None, supabase_url="", supabase_secret_key="")
    monkeypatch.setattr("app.db.supabase.get_settings", lambda: unconfigured)

    response = client.get("/api/health/database")
    get_supabase_admin_client.cache_clear()

    assert response.status_code == 503
    assert response.json()["detail"] == "Database is not configured"
