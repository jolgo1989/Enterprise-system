from fastapi import APIRouter, Depends

from app.api.deps import require_module
from app.schemas.user import CurrentUser

router = APIRouter(tags=["modules"])

# Placeholder endpoints: each one only proves that the module is protected.
# They will be replaced by the real CRM, ERP and BI routes in the next stages.


@router.get("/crm/status")
def crm_status(_: CurrentUser = Depends(require_module("crm"))) -> dict[str, str]:
    return {"module": "crm", "status": "available"}


@router.get("/erp/status")
def erp_status(_: CurrentUser = Depends(require_module("erp"))) -> dict[str, str]:
    return {"module": "erp", "status": "available"}


@router.get("/bi/status")
def bi_status(_: CurrentUser = Depends(require_module("bi"))) -> dict[str, str]:
    return {"module": "bi", "status": "available"}
