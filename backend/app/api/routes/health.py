import logging

from fastapi import APIRouter, Depends, HTTPException, status
from supabase import Client

from app.api.deps import get_db_admin
from app.core.config import get_settings

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict[str, str]:
    settings = get_settings()
    return {"status": "ok", "environment": settings.environment}


@router.get("/health/database")
def database_health_check(client: Client = Depends(get_db_admin)) -> dict[str, str]:
    try:
        client.table("profiles").select("id", count="exact").limit(1).execute()
    except Exception as error:
        logger.error(
            "Database health check failed: %s: %s", type(error).__name__, error
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed",
        ) from error

    return {"status": "ok"}
