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
    """Tiny in-memory stand-in for a Supabase query on one table."""

    def __init__(self, rows=None, error: Exception | None = None):
        self.rows = rows if rows is not None else []
        self.error = error
        self.filters: list[tuple[str, object]] = []
        self.payload: dict | None = None
        self.max_rows: int | None = None

    def select(self, *args, **kwargs):
        return self

    def order(self, *args, **kwargs):
        return self

    def update(self, payload):
        self.payload = payload
        return self

    def eq(self, column, value):
        self.filters.append((column, value))
        return self

    def limit(self, count):
        self.max_rows = count
        return self

    def _matching(self):
        rows = self.rows
        for column, value in self.filters:
            # Only filter when the rows carry that column (profile-only fakes have no id).
            if rows and all(column in row for row in rows):
                rows = [row for row in rows if row[column] == value]
        return rows

    def execute(self):
        if self.error:
            raise self.error
        matching = self._matching()
        if self.payload is not None:
            for row in matching:
                row.update(self.payload)
        if self.max_rows is not None:
            matching = matching[: self.max_rows]
        return FakeResponse(matching)


class FakeAuthUser:
    def __init__(self, id: str, email: str | None):
        self.id = id
        self.email = email


class FakeAdminApi:
    def __init__(self, users):
        self.users = users

    def list_users(self, page=None, per_page=None):
        return self.users


class FakeAuth:
    def __init__(self, users):
        self.admin = FakeAdminApi(users)


class FakeSupabaseClient:
    def __init__(self, rows=None, error: Exception | None = None, auth_users=None):
        self.rows = rows
        self.error = error
        self.auth = FakeAuth(auth_users or [])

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


def set_admin_database(profiles, emails=None):
    """Fake database with several profiles. `emails` maps user id -> email."""
    emails = emails or {}
    users = [FakeAuthUser(p["id"], emails.get(p["id"])) for p in profiles]
    client = FakeSupabaseClient(rows=profiles, auth_users=users)
    app.dependency_overrides[get_db_admin] = lambda: client
    return client
