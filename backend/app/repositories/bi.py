from typing import Any

from supabase import Client

# Sales are grouped by calendar day in the store's time zone, not in UTC.
BUSINESS_TIMEZONE = "America/Bogota"


def get_overview(client: Client, days: int) -> dict[str, Any]:
    """All the BI indicators for the last `days` days, calculated by one database function."""
    response = client.rpc(
        "bi_overview", {"p_days": days, "p_timezone": BUSINESS_TIMEZONE}
    ).execute()
    data = response.data
    return data[0] if isinstance(data, list) else data
