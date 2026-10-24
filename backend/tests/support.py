"""Shared fakes and helpers for the authentication and authorization tests."""

import time

import jwt

from app.api.deps import get_db_admin
from app.main import app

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


def set_profile(role="pending", full_name="Ana Pérez"):
    """Make the fake database return a profile with the given role."""
    profile = {"full_name": full_name, "role": role}
    app.dependency_overrides[get_db_admin] = lambda: FakeSupabaseClient(rows=[profile])


def set_database(client):
    app.dependency_overrides[get_db_admin] = lambda: client
