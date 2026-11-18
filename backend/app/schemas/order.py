from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    field_serializer,
    field_validator,
)

OrderStatus = Literal["completed", "cancelled"]

MAX_ITEMS = 50
MAX_QUANTITY = 10_000


def _empty_to_none(value: Any) -> Any:
    if isinstance(value, str) and not value.strip():
        return None
    return value


Notes = Annotated[str | None, BeforeValidator(_empty_to_none)]


class OrderItemCreate(BaseModel):
    """Only the product and the quantity: the price is always taken from the database."""

    model_config = ConfigDict(extra="forbid")

    product_id: UUID
    quantity: Annotated[int, Field(ge=1, le=MAX_QUANTITY)]


class OrderCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    customer_id: UUID
    notes: Notes = None
    items: Annotated[list[OrderItemCreate], Field(min_length=1, max_length=MAX_ITEMS)]

    @field_validator("notes")
    @classmethod
    def validate_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if len(value) > 500:
            raise ValueError("notes is too long")
        return value

    @field_validator("items")
    @classmethod
    def products_must_be_unique(
        cls, items: list[OrderItemCreate]
    ) -> list[OrderItemCreate]:
        ids = [item.product_id for item in items]
        if len(ids) != len(set(ids)):
            raise ValueError("each product can appear only once; add up the quantities")
        return items


def _money(value: Decimal) -> str:
    # Sent as text ("12.50") so JavaScript never rounds it as a float.
    return f"{value:.2f}"


class OrderItem(BaseModel):
    id: UUID
    product_id: UUID
    sku: str
    product_name: str
    unit_price: Decimal
    quantity: int
    line_total: Decimal

    @field_serializer("unit_price", "line_total")
    def serialize_money(self, value: Decimal) -> str:
        return _money(value)


class OrderCustomer(BaseModel):
    id: UUID
    full_name: str
    email: str | None = None


class OrderSummary(BaseModel):
    id: UUID
    status: OrderStatus
    total: Decimal
    customer_name: str
    created_at: datetime

    @field_serializer("total")
    def serialize_total(self, value: Decimal) -> str:
        return _money(value)


class OrderDetail(BaseModel):
    id: UUID
    status: OrderStatus
    total: Decimal
    notes: str | None = None
    created_at: datetime
    cancelled_at: datetime | None = None
    customer: OrderCustomer
    items: list[OrderItem]

    @field_serializer("total")
    def serialize_total(self, value: Decimal) -> str:
        return _money(value)


class OrderPage(BaseModel):
    items: list[OrderSummary]
    total: int
