from pydantic import BaseModel, ConfigDict

from app.schemas.user import Role


class AdminUser(BaseModel):
    id: str
    email: str | None = None
    full_name: str
    role: Role


class RoleUpdate(BaseModel):
    # Reject unknown fields so nothing else can sneak into an update.
    model_config = ConfigDict(extra="forbid")

    role: Role
