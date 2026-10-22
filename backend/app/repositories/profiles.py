from typing import Any

from supabase import Client


def get_profile_by_id(client: Client, user_id: str) -> dict[str, Any] | None:
    """Return the profile (full_name, role) of a user, or None if it does not exist."""
    response = (
        client.table("profiles")
        .select("full_name, role")
        .eq("id", user_id)
        .limit(1)
        .execute()
    )
    rows = response.data
    return rows[0] if rows else None
