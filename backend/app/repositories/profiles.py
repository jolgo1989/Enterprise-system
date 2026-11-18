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


def list_profiles(client: Client) -> list[dict]:
    """Return every profile (id, full_name, role), ordered by name."""
    response = (
        client.table("profiles")
        .select("id, full_name, role")
        .order("full_name")
        .execute()
    )
    return response.data


def get_emails_by_user_id(client: Client) -> dict[str, str | None]:
    """Map user id -> email using the Supabase Auth admin API (needs the secret key)."""
    users = client.auth.admin.list_users(page=1, per_page=1000)
    return {user.id: user.email for user in users}


def update_profile_role(client: Client, user_id: str, role: str) -> dict | None:
    """Set a user's role. Returns the updated profile, or None if the user does not exist."""
    response = (
        client.table("profiles").update({"role": role}).eq("id", user_id).execute()
    )
    return response.data[0] if response.data else None
