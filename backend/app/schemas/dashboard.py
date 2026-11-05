from pydantic import BaseModel

from app.schemas.bi import Money


class CrmSummary(BaseModel):
    customers: int


class ErpSummary(BaseModel):
    active_products: int
    low_stock_products: int
    orders_today: int


class BiSummary(BaseModel):
    revenue_today: Money
    revenue_week: Money


class DashboardSummary(BaseModel):
    """Only the blocks of the modules the user can use are filled in; the rest are left out."""

    crm: CrmSummary | None = None
    erp: ErpSummary | None = None
    bi: BiSummary | None = None
