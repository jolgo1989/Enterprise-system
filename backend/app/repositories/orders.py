from typing import Any

from postgrest.exceptions import APIError
from supabase import Client

SUMMARY_COLUMNS = "id, status, total, created_at, customer:customers(full_name)"
DETAIL_COLUMNS = (
    "id, status, total, notes, created_at, cancelled_at, "
    "customer:customers(id, full_name, email), "
    "items:order_items(id, product_id, sku, product_name, unit_price, quantity, line_total)"
)


class OrderRuleError(Exception):
    """Base class for the business rules enforced by the database functions."""

    def __init__(self, detail: str | None = None):
        super().__init__(detail)
        self.detail = detail


class UnknownCustomerError(OrderRuleError): ...


class UnknownProductError(OrderRuleError): ...


class ProductUnavailableError(OrderRuleError): ...


class NotEnoughStockError(OrderRuleError): ...


class InvalidOrderError(OrderRuleError): ...


class OrderNotFoundError(OrderRuleError): ...


class OrderAlreadyCancelledError(OrderRuleError): ...


# Custom SQLSTATE codes raised by create_order / cancel_order (see migration 005).
ERRORS = {
    "PS001": UnknownProductError,
    "PS002": ProductUnavailableError,
    "PS003": NotEnoughStockError,
    "PS004": UnknownCustomerError,
    "PS005": OrderNotFoundError,
    "PS006": OrderAlreadyCancelledError,
    "PS007": InvalidOrderError,
}


def _translate(error: APIError) -> None:
    """Raise the matching business error for a database function failure."""
    error_class = ERRORS.get(getattr(error, "code", None))
    if error_class is None:
        raise error
    raise error_class(getattr(error, "details", None)) from error


def _scalar(data: Any) -> str:
    """The functions return one uuid; depending on the client it may arrive wrapped in a list."""
    return data[0] if isinstance(data, list) else data


def list_orders(
    client: Client, status: str | None, customer_id: str | None, limit: int, offset: int
) -> tuple[list[dict[str, Any]], int]:
    query = client.table("orders").select(SUMMARY_COLUMNS, count="exact")
    if status:
        query = query.eq("status", status)
    if customer_id:
        query = query.eq("customer_id", customer_id)

    response = (
        query.order("created_at", desc=True).range(offset, offset + limit - 1).execute()
    )
    rows = [
        {**row, "customer_name": row["customer"]["full_name"]} for row in response.data
    ]
    return rows, response.count if response.count is not None else len(rows)


def get_order(client: Client, order_id: str) -> dict[str, Any] | None:
    response = (
        client.table("orders")
        .select(DETAIL_COLUMNS)
        .eq("id", order_id)
        .limit(1)
        .execute()
    )
    if not response.data:
        return None
    row = response.data[0]
    row["items"] = sorted(row["items"], key=lambda item: item["product_name"])
    return row


def create_order(
    client: Client,
    customer_id: str,
    user_id: str,
    notes: str | None,
    items: list[dict[str, Any]],
) -> str:
    """Create the order and take its units out of stock, all in one database transaction."""
    try:
        response = client.rpc(
            "create_order",
            {
                "p_customer_id": customer_id,
                "p_user_id": user_id,
                "p_notes": notes,
                "p_items": items,
            },
        ).execute()
    except APIError as error:
        _translate(error)
    return _scalar(response.data)


def cancel_order(client: Client, order_id: str, user_id: str) -> str:
    """Cancel the order and put its units back into stock, in one database transaction."""
    try:
        response = client.rpc(
            "cancel_order", {"p_order_id": order_id, "p_user_id": user_id}
        ).execute()
    except APIError as error:
        _translate(error)
    return _scalar(response.data)
