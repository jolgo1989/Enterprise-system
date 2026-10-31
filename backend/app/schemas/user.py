from typing import Literal

from pydantic import BaseModel

Role = Literal["pending", "seller", "warehouse", "manager", "admin"]
Module = Literal["crm", "erp", "bi", "admin"]
Permission = Literal["products:write", "orders:create", "orders:cancel"]


class CurrentUser(BaseModel):
    id: str
    email: str | None = None
    full_name: str
    role: Role
    modules: list[Module]
    permissions: list[Permission]
