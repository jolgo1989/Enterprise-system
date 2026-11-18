import logging

from fastapi import APIRouter, Depends, HTTPException, status
from supabase import Client

from app.api.deps import get_current_user, get_db_admin
from app.repositories import dashboard as repo
from app.schemas.dashboard import BiSummary, CrmSummary, DashboardSummary, ErpSummary
from app.schemas.user import CurrentUser

logger = logging.getLogger(__name__)

router = APIRouter(tags=["dashboard"])


@router.get(
    "/dashboard/summary",
    response_model=DashboardSummary,
    response_model_exclude_none=True,
)
def dashboard_summary(
    current_user: CurrentUser = Depends(get_current_user),
    client: Client = Depends(get_db_admin),
) -> DashboardSummary:
    """Real numbers for the main page. Each block is included only if the role has that module."""
    modules = current_user.modules
    if not modules:
        return (
            DashboardSummary()
        )  # a pending user gets nothing, and the database is not asked

    try:
        data = repo.get_summary(client)
        return DashboardSummary(
            crm=CrmSummary(**data) if "crm" in modules else None,
            erp=ErpSummary(**data) if "erp" in modules else None,
            bi=BiSummary(**data) if "bi" in modules else None,
        )
    except Exception as error:
        logger.error("Dashboard summary failed: %s: %s", type(error).__name__, error)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed",
        ) from error
