from typing import Any

from postgrest.exceptions import APIError
from supabase import Client

from app.repositories.search import clean_search

COLUMNS = "id, sku, name, description, price, stock, min_stock, is_active, created_at, updated_at"
UNIQUE_VIOLATION = "23505"
CHECK_VIOLATION = "23514"
NO_DATA_FOUND = "P0002"


class DuplicateSkuError(Exception):
    """Another product already uses this SKU."""


class InsufficientStockError(Exception):
    """The adjustment would leave the product with negative stock."""


def _code(error: APIError) -> str | None:
    return getattr(error, "code", None)


def _raise_if_duplicate(error: APIError) -> None:
    if _code(error) == UNIQUE_VIOLATION:
        raise DuplicateSkuError from error
    raise error


def list_products(
    client: Client, search: str | None, include_inactive: bool, limit: int, offset: int
) -> tuple[list[dict[str, Any]], int]:
    query = client.table("products").select(COLUMNS, count="exact")

    if not include_inactive:
        query = query.eq("is_active", True)

    term = clean_search(search) if search else ""
    if term:
        pattern = f"%{term}%"
        query = query.or_(f"name.ilike.{pattern},sku.ilike.{pattern}")

    response = query.order("name").range(offset, offset + limit - 1).execute()
    return response.data, response.count if response.count is not None else len(
        response.data
    )


def get_product(client: Client, product_id: str) -> dict[str, Any] | None:
    response = (
        client.table("products").select(COLUMNS).eq("id", product_id).limit(1).execute()
    )
    return response.data[0] if response.data else None


def create_product(
    client: Client, data: dict[str, Any], created_by: str
) -> dict[str, Any]:
    try:
        response = (
            client.table("products")
            .insert({**data, "created_by": created_by})
            .execute()
        )
    except APIError as error:
        _raise_if_duplicate(error)
    return response.data[0]


def update_product(
    client: Client, product_id: str, data: dict[str, Any]
) -> dict[str, Any] | None:
    try:
        response = client.table("products").update(data).eq("id", product_id).execute()
    except APIError as error:
        _raise_if_duplicate(error)
    return response.data[0] if response.data else None


def adjust_stock(
    client: Client, product_id: str, delta: int, reason: str, user_id: str
) -> dict[str, Any] | None:
    """Change stock atomically through the database function. None if the product is missing."""
    try:
        response = client.rpc(
            "adjust_product_stock",
            {
                "p_product_id": product_id,
                "p_delta": delta,
                "p_reason": reason,
                "p_user_id": user_id,
            },
        ).execute()
    except APIError as error:
        if _code(error) == NO_DATA_FOUND:
            return None
        if _code(error) == CHECK_VIOLATION:
            raise InsufficientStockError from error
        raise

    data = response.data
    return data[0] if isinstance(data, list) else data
