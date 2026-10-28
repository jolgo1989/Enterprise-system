import re
from typing import Any

from postgrest.exceptions import APIError
from supabase import Client

COLUMNS = "id, full_name, email, phone, company, notes, created_at, updated_at"
UNIQUE_VIOLATION = "23505"


class DuplicateEmailError(Exception):
    """Another customer already uses this email."""


def _clean_search(term: str) -> str:
    # The term ends up inside a PostgREST filter string, where , ( ) . * have meaning.
    # Keeping only harmless characters means it can never alter the filter itself.
    return re.sub(r"[^\w@\- ]", "", term, flags=re.UNICODE).strip()


def _raise_if_duplicate(error: APIError) -> None:
    if getattr(error, "code", None) == UNIQUE_VIOLATION:
        raise DuplicateEmailError from error
    raise error


def list_customers(
    client: Client, search: str | None, limit: int, offset: int
) -> tuple[list[dict[str, Any]], int]:
    query = client.table("customers").select(COLUMNS, count="exact")

    term = _clean_search(search) if search else ""
    if term:
        pattern = f"%{term}%"
        query = query.or_(
            f"full_name.ilike.{pattern},email.ilike.{pattern},company.ilike.{pattern}"
        )

    response = query.order("full_name").range(offset, offset + limit - 1).execute()
    return response.data, response.count if response.count is not None else len(response.data)


def get_customer(client: Client, customer_id: str) -> dict[str, Any] | None:
    response = client.table("customers").select(COLUMNS).eq("id", customer_id).limit(1).execute()
    return response.data[0] if response.data else None


def create_customer(client: Client, data: dict[str, Any], created_by: str) -> dict[str, Any]:
    try:
        response = client.table("customers").insert({**data, "created_by": created_by}).execute()
    except APIError as error:
        _raise_if_duplicate(error)
    return response.data[0]


def update_customer(client: Client, customer_id: str, data: dict[str, Any]) -> dict[str, Any] | None:
    try:
        response = client.table("customers").update(data).eq("id", customer_id).execute()
    except APIError as error:
        _raise_if_duplicate(error)
    return response.data[0] if response.data else None


def delete_customer(client: Client, customer_id: str) -> bool:
    response = client.table("customers").delete().eq("id", customer_id).execute()
    return bool(response.data)
