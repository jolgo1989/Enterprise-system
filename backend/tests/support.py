"""Shared fakes and helpers for the authentication and authorization tests."""

import time
from datetime import UTC, datetime
from uuid import uuid4

import jwt
from postgrest.exceptions import APIError

from app.api.deps import get_db_admin
from app.main import app

USER_ID = "12e2e3f0-7568-43fd-b3f0-0798dd32a489"
ISSUER = "https://test-project.supabase.co/auth/v1"


# What the real database does for us, simulated per table.
UNIQUE_FIELDS = {"customers": "email", "products": "sku"}
TABLE_DEFAULTS = {
    "customers": {"email": None, "phone": None, "company": None, "notes": None},
    "products": {"description": None, "stock": 0, "min_stock": 0, "is_active": True},
}


class FakeResponse:
    def __init__(self, data, count=None):
        self.data = data
        self.count = count


class FakeQuery:
    """Tiny in-memory stand-in for a Supabase query on one table."""

    def __init__(self, rows=None, error: Exception | None = None, table_name: str = ""):
        self.rows = rows if rows is not None else []
        self.error = error
        self.table_name = table_name
        self.filters: list[tuple[str, object]] = []
        self.search_terms: list[tuple[list[str], str]] = []
        self.payload: dict | None = None
        self.new_row: dict | None = None
        self.deleting = False
        self.max_rows: int | None = None
        self.range_bounds: tuple[int, int] | None = None
        self.wants_count = False

    def select(self, *args, count=None, **kwargs):
        self.wants_count = count is not None
        return self

    def order(self, *args, **kwargs):
        return self

    def update(self, payload):
        self.payload = payload
        return self

    def insert(self, payload):
        self.new_row = payload
        return self

    def delete(self):
        self.deleting = True
        return self

    def eq(self, column, value):
        self.filters.append((column, value))
        return self

    def limit(self, count):
        self.max_rows = count
        return self

    def range(self, start, end):
        self.range_bounds = (start, end)
        return self

    def or_(self, expression):
        # Understands "col.ilike.%term%,col2.ilike.%term%" (what the repository sends).
        columns = [part.split(".")[0] for part in expression.split(",")]
        term = expression.split(",")[0].split(".", 2)[2].strip("%").lower()
        self.search_terms.append((columns, term))
        return self

    def _matching(self):
        rows = self.rows
        for column, value in self.filters:
            # Only filter when the rows carry that column (profile-only fakes have no id).
            if rows and all(column in row for row in rows):
                rows = [row for row in rows if row[column] == value]
        for columns, term in self.search_terms:
            rows = [
                row for row in rows
                if any(term in str(row.get(column) or "").lower() for column in columns)
            ]
        return rows

    def _check_unique(self, value, ignore_rows=()):
        """Simulates the unique index: customers.email (any case) and products.sku."""
        field = UNIQUE_FIELDS.get(self.table_name)
        if not field or not value:
            return
        for row in self.rows:
            if row not in ignore_rows and str(row.get(field) or "").lower() == str(value).lower():
                raise APIError({"code": "23505", "message": "duplicate key", "details": "", "hint": ""})

    def execute(self):
        if self.error:
            raise self.error

        if self.new_row is not None:
            field = UNIQUE_FIELDS.get(self.table_name)
            self._check_unique(self.new_row.get(field) if field else None)
            now = datetime.now(UTC).isoformat()
            row = {
                "id": str(uuid4()),
                **TABLE_DEFAULTS.get(self.table_name, {}),
                "created_at": now,
                "updated_at": now,
                **self.new_row,
            }
            self.rows.append(row)
            return FakeResponse([row])

        matching = self._matching()

        if self.deleting:
            for row in matching:
                self.rows.remove(row)
            return FakeResponse(matching)

        if self.payload is not None:
            field = UNIQUE_FIELDS.get(self.table_name)
            if field and field in self.payload:
                self._check_unique(self.payload[field], ignore_rows=matching)
            for row in matching:
                row.update(self.payload)
            return FakeResponse(matching)

        total = len(matching)
        if self.range_bounds is not None:
            start, end = self.range_bounds
            matching = matching[start : end + 1]
        if self.max_rows is not None:
            matching = matching[: self.max_rows]
        return FakeResponse(matching, count=total if self.wants_count else None)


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
    def __init__(self, rows=None, error: Exception | None = None, auth_users=None, tables=None):
        self.rows = rows
        self.error = error
        self.tables = tables or {}
        self.auth = FakeAuth(auth_users or [])

    def table(self, name: str):
        rows = self.tables.get(name, self.rows)
        return FakeQuery(rows, self.error, table_name=name)

    def rpc(self, name: str, params: dict):
        return FakeRpc(self, name, params)


class FakeRpc:
    """Simulates the adjust_product_stock database function."""

    def __init__(self, client, name, params):
        self.client = client
        self.name = name
        self.params = params

    def execute(self):
        if self.client.error:
            raise self.client.error
        assert self.name == "adjust_product_stock", f"unexpected rpc {self.name}"

        products = self.client.tables["products"]
        product = next((p for p in products if p["id"] == self.params["p_product_id"]), None)
        if product is None:
            raise APIError({"code": "P0002", "message": "product not found", "details": "", "hint": ""})

        new_stock = product["stock"] + self.params["p_delta"]
        if new_stock < 0:  # the CHECK (stock >= 0) constraint
            raise APIError({"code": "23514", "message": "check violation", "details": "", "hint": ""})

        product["stock"] = new_stock
        self.client.tables.setdefault("stock_movements", []).append(
            {
                "product_id": product["id"],
                "delta": self.params["p_delta"],
                "reason": self.params["p_reason"],
                "created_by": self.params["p_user_id"],
            }
        )
        # The real function returns a single object, not a list.
        return FakeResponse(dict(product))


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


def set_crm_database(role="seller", customers=None):
    """Fake database with the current user's profile and a customers table."""
    profile = {"id": USER_ID, "full_name": "Ana Pérez", "role": role}
    client = FakeSupabaseClient(
        tables={"profiles": [profile], "customers": customers if customers is not None else []}
    )
    app.dependency_overrides[get_db_admin] = lambda: client
    return client


def set_erp_database(role="warehouse", products=None):
    """Fake database with the current user's profile, a products table and a ledger."""
    profile = {"id": USER_ID, "full_name": "Ana Pérez", "role": role}
    client = FakeSupabaseClient(
        tables={
            "profiles": [profile],
            "products": products if products is not None else [],
            "stock_movements": [],
        }
    )
    app.dependency_overrides[get_db_admin] = lambda: client
    return client
