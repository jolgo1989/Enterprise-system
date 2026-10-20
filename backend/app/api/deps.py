import logging

from fastapi import HTTPException, status
from supabase import Client

from app.db.supabase import DatabaseNotConfiguredError, get_supabase_admin_client

logger = logging.getLogger(__name__)


def get_db_admin() -> Client:
    """FastAPI dependency that provides the admin Supabase client."""
    try:
        return get_supabase_admin_client()
    except DatabaseNotConfiguredError as error:
        logger.error("Database is not configured: %s", error)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not configured",
        ) from error
