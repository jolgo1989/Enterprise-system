import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from supabase import Client

from app.api.deps import get_db_admin, require_module
from app.repositories.profiles import (
    get_emails_by_user_id,
    list_profiles,
    update_profile_role,
)
from app.schemas.admin import AdminUser, RoleUpdate
from app.schemas.user import CurrentUser

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["admin"])


def _database_error(error: Exception) -> HTTPException:
    logger.error("Admin database operation failed: %s: %s", type(error).__name__, error)
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Database connection failed",
    )


@router.get("/users", response_model=list[AdminUser])
def list_users(
    _: CurrentUser = Depends(require_module("admin")),
    client: Client = Depends(get_db_admin),
) -> list[AdminUser]:
    try:
        profiles = list_profiles(client)
        emails = get_emails_by_user_id(client)
    except Exception as error:
        raise _database_error(error) from error

    return [
        AdminUser(
            id=profile["id"],
            email=emails.get(profile["id"]),
            full_name=profile["full_name"],
            role=profile["role"],
        )
        for profile in profiles
    ]


@router.patch("/users/{user_id}/role", response_model=AdminUser)
def change_user_role(
    user_id: UUID,
    body: RoleUpdate,
    current_user: CurrentUser = Depends(require_module("admin")),
    client: Client = Depends(get_db_admin),
) -> AdminUser:
    # An admin cannot change their own role: this prevents locking everyone out.
    if str(user_id) == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot change your own role",
        )

    try:
        updated = update_profile_role(client, str(user_id), body.role)
        emails = get_emails_by_user_id(client) if updated else {}
    except Exception as error:
        raise _database_error(error) from error

    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    return AdminUser(
        id=updated["id"],
        email=emails.get(updated["id"]),
        full_name=updated["full_name"],
        role=updated["role"],
    )
