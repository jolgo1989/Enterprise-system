import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from supabase import Client

from app.api.deps import get_db_admin, require_module
from app.repositories import bi as repo
from app.schemas.bi import BiOverview

logger = logging.getLogger(__name__)

# BI is read-only and only for roles with the "bi" module (manager and admin).
router = APIRouter(
    prefix="/bi",
    tags=["bi"],
    dependencies=[Depends(require_module("bi"))],
)


@router.get("/overview", response_model=BiOverview)
def overview(
    days: Annotated[int, Query(ge=1, le=365)] = 30,
    client: Client = Depends(get_db_admin),
) -> BiOverview:
    try:
        return BiOverview(**repo.get_overview(client, days))
    except Exception as error:
        logger.error("BI overview failed: %s: %s", type(error).__name__, error)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed",
        ) from error
