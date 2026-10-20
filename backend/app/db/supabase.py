from functools import lru_cache

from supabase import Client, create_client

from app.core.config import get_settings


class DatabaseNotConfiguredError(RuntimeError):
    """Raised when the Supabase URL or secret key is missing from backend/.env."""


@lru_cache
def get_supabase_admin_client() -> Client:
    """Return a Supabase client that uses the SECRET key.

    This client bypasses Row Level Security, so it must only be used in backend
    code that has already checked who the user is and what they may do.
    """
    settings = get_settings()
    secret_key = settings.supabase_secret_key.get_secret_value()

    if not settings.supabase_url or not secret_key:
        raise DatabaseNotConfiguredError(
            "SUPABASE_URL and SUPABASE_SECRET_KEY must be set in backend/.env"
        )

    return create_client(settings.supabase_url, secret_key)
