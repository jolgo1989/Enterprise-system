from app.schemas.user import Module, Permission, Role

# Which modules each role can use. This is the single place that defines it.
ROLE_MODULES: dict[str, tuple[Module, ...]] = {
    "pending": (),
    "seller": ("crm", "erp"),
    "warehouse": ("erp",),
    "manager": ("crm", "erp", "bi"),
    "admin": ("crm", "erp", "bi", "admin"),
}

# Finer actions inside a module (see the table in the README).
ROLE_PERMISSIONS: dict[str, tuple[Permission, ...]] = {
    "pending": (),
    "seller": ("orders:create",),
    "warehouse": ("products:write",),
    "manager": ("products:write", "orders:create", "orders:cancel"),
    "admin": ("products:write", "orders:create", "orders:cancel"),
}


def get_modules_for_role(role: str) -> list[Module]:
    """Return the modules a role may use. Unknown roles get no access."""
    return list(ROLE_MODULES.get(role, ()))


def get_permissions_for_role(role: str) -> list[Permission]:
    """Return the specific actions a role may perform. Unknown roles get none."""
    return list(ROLE_PERMISSIONS.get(role, ()))
