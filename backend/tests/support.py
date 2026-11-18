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
                row
                for row in rows
                if any(term in str(row.get(column) or "").lower() for column in columns)
            ]
        return rows

    def _check_unique(self, value, ignore_rows=()):
        """Simulates the unique index: customers.email (any case) and products.sku."""
        field = UNIQUE_FIELDS.get(self.table_name)
        if not field or not value:
            return
        for row in self.rows:
            if (
                row not in ignore_rows
                and str(row.get(field) or "").lower() == str(value).lower()
            ):
                raise APIError(
                    {
                        "code": "23505",
                        "message": "duplicate key",
                        "details": "",
                        "hint": "",
                    }
                )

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
    def __init__(
        self, rows=None, error: Exception | None = None, auth_users=None, tables=None
    ):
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
    """Simulates the database functions: adjust_product_stock, create_order, cancel_order.

    Like the real functions, they check everything first and change nothing if any rule fails.
    """

    def __init__(self, client, name, params):
        self.client = client
        self.name = name
        self.params = params

    @staticmethod
    def _error(code, message, details=""):
        return APIError(
            {"code": code, "message": message, "details": details, "hint": ""}
        )

    def execute(self):
        if self.client.error:
            raise self.client.error
        handler = {
            "adjust_product_stock": self._adjust_product_stock,
            "create_order": self._create_order,
            "cancel_order": self._cancel_order,
            "bi_overview": self._bi_overview,
            "dashboard_summary": self._dashboard_summary,
        }[self.name]
        return handler()

    def _bi_overview(self):
        # The real calculation is tested on a real Postgres; here we only record the call
        # and return the prepared answer.
        self.client.tables.setdefault("rpc_calls", []).append((self.name, self.params))
        return FakeResponse(self.client.tables["bi_overview"])

    def _dashboard_summary(self):
        self.client.tables.setdefault("rpc_calls", []).append((self.name, self.params))
        return FakeResponse(self.client.tables["dashboard_summary"])

    def _movement(self, product_id, delta, reason, user_id):
        self.client.tables.setdefault("stock_movements", []).append(
            {
                "product_id": product_id,
                "delta": delta,
                "reason": reason,
                "created_by": user_id,
            }
        )

    def _adjust_product_stock(self):
        products = self.client.tables["products"]
        product = next(
            (p for p in products if p["id"] == self.params["p_product_id"]), None
        )
        if product is None:
            raise self._error("P0002", "product not found")

        new_stock = product["stock"] + self.params["p_delta"]
        if new_stock < 0:  # the CHECK (stock >= 0) constraint
            raise self._error("23514", "check violation")

        product["stock"] = new_stock
        self._movement(
            product["id"],
            self.params["p_delta"],
            self.params["p_reason"],
            self.params["p_user_id"],
        )
        # The real function returns a single object, not a list.
        return FakeResponse(dict(product))

    def _create_order(self):
        p = self.params
        tables = self.client.tables
        if not p["p_items"]:
            raise self._error("PS007", "order needs at least one item")

        customer = next(
            (c for c in tables["customers"] if c["id"] == p["p_customer_id"]), None
        )
        if customer is None:
            raise self._error("PS004", "customer not found")

        # First check every item (nothing is changed yet)...
        staged = []
        for item in sorted(p["p_items"], key=lambda i: i["product_id"]):
            if item["quantity"] <= 0:
                raise self._error("PS007", "invalid quantity")
            product = next(
                (x for x in tables["products"] if x["id"] == item["product_id"]), None
            )
            if product is None:
                raise self._error("PS001", "product not found", item["product_id"])
            if not product["is_active"]:
                raise self._error("PS002", "product is not available", product["sku"])
            if product["stock"] < item["quantity"]:
                raise self._error("PS003", "not enough stock", product["sku"])
            staged.append((product, item["quantity"]))

        # ...then apply everything.
        order_id = str(uuid4())
        order_items = []
        total = 0.0
        for product, quantity in staged:
            product["stock"] -= quantity
            self._movement(product["id"], -quantity, "sale", p["p_user_id"])
            line_total = round(product["price"] * quantity, 2)
            total += line_total
            order_items.append(
                {
                    "id": str(uuid4()),
                    "product_id": product["id"],
                    "sku": product["sku"],
                    "product_name": product["name"],
                    "unit_price": product["price"],
                    "quantity": quantity,
                    "line_total": line_total,
                }
            )

        now = datetime.now(UTC).isoformat()
        tables.setdefault("orders", []).append(
            {
                "id": order_id,
                "status": "completed",
                "total": round(total, 2),
                "notes": p["p_notes"],
                "created_at": now,
                "cancelled_at": None,
                "created_by": p["p_user_id"],
                "customer_id": customer["id"],
                "customer": {
                    "id": customer["id"],
                    "full_name": customer["full_name"],
                    "email": customer.get("email"),
                },
                "items": order_items,
            }
        )
        # The real function returns a single uuid, not a list.
        return FakeResponse(order_id)

    def _cancel_order(self):
        p = self.params
        tables = self.client.tables
        order = next(
            (o for o in tables.get("orders", []) if o["id"] == p["p_order_id"]), None
        )
        if order is None:
            raise self._error("PS005", "order not found")
        if order["status"] == "cancelled":
            raise self._error("PS006", "order already cancelled")

        for item in order["items"]:
            product = next(
                x for x in tables["products"] if x["id"] == item["product_id"]
            )
            product["stock"] += item["quantity"]
            self._movement(product["id"], item["quantity"], "return", p["p_user_id"])

        order["status"] = "cancelled"
        order["cancelled_at"] = datetime.now(UTC).isoformat()
        return FakeResponse(p["p_order_id"])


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
        tables={
            "profiles": [profile],
            "customers": customers if customers is not None else [],
        }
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


def set_orders_database(role="seller", customers=None, products=None, orders=None):
    """Fake database for the orders tests: profile, customers, products, orders and the ledger."""
    profile = {"id": USER_ID, "full_name": "Ana Pérez", "role": role}
    client = FakeSupabaseClient(
        tables={
            "profiles": [profile],
            "customers": customers if customers is not None else [],
            "products": products if products is not None else [],
            "orders": orders if orders is not None else [],
            "stock_movements": [],
        }
    )
    app.dependency_overrides[get_db_admin] = lambda: client
    return client


def set_bi_database(role="manager", overview=None):
    """Fake database for the BI tests: the profile and a prepared bi_overview answer."""
    profile = {"id": USER_ID, "full_name": "Ana Pérez", "role": role}
    client = FakeSupabaseClient(
        tables={"profiles": [profile], "bi_overview": overview, "rpc_calls": []}
    )
    app.dependency_overrides[get_db_admin] = lambda: client
    return client


def set_dashboard_database(role="manager", summary=None):
    """Fake database for the dashboard tests: the profile and a prepared dashboard_summary answer."""
    profile = {"id": USER_ID, "full_name": "Ana Pérez", "role": role}
    client = FakeSupabaseClient(
        tables={"profiles": [profile], "dashboard_summary": summary, "rpc_calls": []}
    )
    app.dependency_overrides[get_db_admin] = lambda: client
    return client
