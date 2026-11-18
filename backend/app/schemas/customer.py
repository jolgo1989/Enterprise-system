import re
from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    StringConstraints,
    field_validator,
    model_validator,
)

MAX_LENGTHS = {"company": 120, "notes": 1000}
PHONE_PATTERN = re.compile(r"^[0-9+()\-\s]{6,30}$")


def _empty_to_none(value: Any) -> Any:
    """Treat blank strings as 'not provided'."""
    if isinstance(value, str) and not value.strip():
        return None
    return value


Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)
]
Company = Annotated[str | None, BeforeValidator(_empty_to_none)]
Notes = Annotated[str | None, BeforeValidator(_empty_to_none)]
Phone = Annotated[str | None, BeforeValidator(_empty_to_none)]
Email = Annotated[EmailStr | None, BeforeValidator(_empty_to_none)]


class _CustomerFields(BaseModel):
    # Reject unknown fields: clients can only send what we define here.
    model_config = ConfigDict(extra="forbid")

    @field_validator("phone", check_fields=False)
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not PHONE_PATTERN.fullmatch(value):
            raise ValueError("Invalid phone number")
        return value

    @field_validator("company", "notes", check_fields=False)
    @classmethod
    def validate_free_text(cls, value: str | None, info) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if len(value) > MAX_LENGTHS[info.field_name]:
            raise ValueError(f"{info.field_name} is too long")
        return value

    @field_validator("email", check_fields=False)
    @classmethod
    def normalize_email(cls, value: str | None) -> str | None:
        return value.lower() if value else None


class CustomerCreate(_CustomerFields):
    full_name: Name
    email: Email = None
    phone: Phone = None
    company: Company = None
    notes: Notes = None


class CustomerUpdate(_CustomerFields):
    """Partial update: only the fields the client sends are changed."""

    full_name: Name | None = None
    email: Email = None
    phone: Phone = None
    company: Company = None
    notes: Notes = None

    @model_validator(mode="after")
    def check_update(self) -> "CustomerUpdate":
        if not self.model_fields_set:
            raise ValueError("Send at least one field to update")
        if "full_name" in self.model_fields_set and self.full_name is None:
            raise ValueError("full_name cannot be empty")
        return self


class Customer(BaseModel):
    id: UUID
    full_name: str
    email: str | None = None
    phone: str | None = None
    company: str | None = None
    notes: str | None = None
    created_at: datetime
    updated_at: datetime


class CustomerPage(BaseModel):
    items: list[Customer]
    total: int
