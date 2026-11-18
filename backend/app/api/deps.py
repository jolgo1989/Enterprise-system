import logging
from collections.abc import Callable

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from supabase import Client

from app.core.security import (
    AuthServiceUnavailableError,
    InvalidTokenError,
    verify_access_token,
)
from app.db.supabase import DatabaseNotConfiguredError, get_supabase_admin_client
from app.repositories.profiles import get_profile_by_id
from app.schemas.user import CurrentUser, Module, Permission
from app.services.authorization import get_modules_for_role, get_permissions_for_role

logger = logging.getLogger(__name__)

bearer_scheme = HTTPBearer(auto_error=False)


def get_db_admin() -> Client:
    """FastAPI dependency that provides the admin Supabase client."""
    try:
        return get_supabase_admin_client()
    except DatabaseNotConfiguredError as error:
        logger.error("Database is not configured: %s", error)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not configured",
        ) from error


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    client: Client = Depends(get_db_admin),
) -> CurrentUser:
    """Authenticate the request: verify the Bearer token and load the user's profile.

    The role always comes from the database, never from the token, so a role
    change made by an admin applies immediately.
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        claims = verify_access_token(credentials.credentials)
    except InvalidTokenError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error
    except AuthServiceUnavailableError as error:
        logger.error("Token verification unavailable: %s", error)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable",
        ) from error

    user_id = claims["sub"]

    try:
        profile = get_profile_by_id(client, user_id)
    except Exception as error:
        logger.error("Could not load profile: %s: %s", type(error).__name__, error)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed",
        ) from error

    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User profile not found",
        )

    return CurrentUser(
        id=user_id,
        email=claims.get("email"),
        full_name=profile["full_name"],
        role=profile["role"],
        modules=get_modules_for_role(profile["role"]),
        permissions=get_permissions_for_role(profile["role"]),
    )


def require_module(module: Module) -> Callable[..., CurrentUser]:
    """Build a dependency that only lets users through if their role includes `module`."""

    def dependency(
        current_user: CurrentUser = Depends(get_current_user),
    ) -> CurrentUser:
        if module not in current_user.modules:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have access to this module",
            )
        return current_user

    return dependency


def require_permission(permission: Permission) -> Callable[..., CurrentUser]:
    """Build a dependency that only lets users through if their role grants `permission`."""

    def dependency(
        current_user: CurrentUser = Depends(get_current_user),
    ) -> CurrentUser:
        if permission not in current_user.permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission for this action",
            )
        return current_user

    return dependency
