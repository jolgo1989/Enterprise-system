from datetime import date
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, PlainSerializer

# Money is sent as text with two decimals ("68001.00") so JavaScript never rounds it as a float.
Money = Annotated[
    Decimal, PlainSerializer(lambda value: f"{value:.2f}", return_type=str)
]


class Period(BaseModel):
    days: int
    start: date
    end: date


class Kpis(BaseModel):
    revenue: Money
    revenue_previous: Money
    orders: int
    orders_previous: int
    average_ticket: Money
    units_sold: int
    units_restocked: int
    cancelled_orders: int
    new_customers: int
    low_stock_products: int
    inventory_value: Money


class SalesDay(BaseModel):
    day: date
    orders: int
    revenue: Money


class TopProduct(BaseModel):
    product_id: UUID
    sku: str
    name: str
    units: int
    revenue: Money


class TopCustomer(BaseModel):
    customer_id: UUID
    full_name: str
    orders: int
    revenue: Money


class LowStockProduct(BaseModel):
    id: UUID
    sku: str
    name: str
    stock: int
    min_stock: int


class BiOverview(BaseModel):
    period: Period
    kpis: Kpis
    sales_by_day: list[SalesDay]
    top_products: list[TopProduct]
    top_customers: list[TopCustomer]
    low_stock: list[LowStockProduct]
