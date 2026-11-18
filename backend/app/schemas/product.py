from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    field_serializer,
    field_validator,
    model_validator,
)

MAX_STOCK_CHANGE = 1_000_000
SKU_PATTERN = r"^[A-Z0-9][A-Z0-9._-]{1,39}$"

StockReason = Literal["restock", "damage", "correction", "return"]


def _empty_to_none(value: Any) -> Any:
    """Treat blank strings as 'not provided'."""
    if isinstance(value, str) and not value.strip():
        return None
    return value


def _normalize_sku(value: Any) -> Any:
    return value.strip().upper() if isinstance(value, str) else value


Sku = Annotated[
    str, BeforeValidator(_normalize_sku), StringConstraints(pattern=SKU_PATTERN)
]
Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)
]
Description = Annotated[str | None, BeforeValidator(_empty_to_none)]
# Money is a Decimal, never a float: floats cannot represent 0.10 exactly.
Price = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
Quantity = Annotated[int, Field(ge=0, le=MAX_STOCK_CHANGE)]


class _ProductFields(BaseModel):
    # Reject unknown fields: stock can only change through the stock endpoint.
    model_config = ConfigDict(extra="forbid")

    @field_validator("description", check_fields=False)
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if len(value) > 1000:
            raise ValueError("description is too long")
        return value


class ProductCreate(_ProductFields):
    sku: Sku
    name: Name
    description: Description = None
    price: Price
    min_stock: Quantity = 0
    is_active: bool = True


class ProductUpdate(_ProductFields):
    """Partial update: only the fields the client sends are changed."""

    sku: Sku | None = None
    name: Name | None = None
    description: Description = None
    price: Price | None = None
    min_stock: Quantity | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def check_update(self) -> "ProductUpdate":
        if not self.model_fields_set:
            raise ValueError("Send at least one field to update")
        for field in ("sku", "name", "price", "min_stock", "is_active"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be empty")
        return self


class StockAdjustment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    delta: Annotated[int, Field(ge=-MAX_STOCK_CHANGE, le=MAX_STOCK_CHANGE)]
    reason: StockReason

    @field_validator("delta")
    @classmethod
    def delta_must_not_be_zero(cls, value: int) -> int:
        if value == 0:
            raise ValueError("delta cannot be zero")
        return value


class Product(BaseModel):
    id: UUID
    sku: str
    name: str
    description: str | None = None
    price: Decimal
    stock: int
    min_stock: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    @field_serializer("price")
    def serialize_price(self, value: Decimal) -> str:
        # Sent as text ("12.50") so JavaScript never rounds it as a float.
        return f"{value:.2f}"


class ProductPage(BaseModel):
    items: list[Product]
    total: int
