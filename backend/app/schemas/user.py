from typing import Literal

from pydantic import BaseModel

Role = Literal["pending", "seller", "warehouse", "manager", "admin"]


class CurrentUser(BaseModel):
    id: str
    email: str | None = None
    full_name: str
    role: Role
