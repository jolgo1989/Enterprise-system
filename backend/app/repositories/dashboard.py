from typing import Any

from supabase import Client

from app.repositories.bi import BUSINESS_TIMEZONE


def get_summary(client: Client) -> dict[str, Any]:
    """Every dashboard number, calculated by one database function."""
    response = client.rpc(
        "dashboard_summary", {"p_timezone": BUSINESS_TIMEZONE}
    ).execute()
    data = response.data
    return data[0] if isinstance(data, list) else data
