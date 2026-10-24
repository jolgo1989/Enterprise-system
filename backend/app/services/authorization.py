from app.schemas.user import Module, Role

# Which modules each role can use. This is the single place that defines it.
ROLE_MODULES: dict[str, tuple[Module, ...]] = {
    "pending": (),
    "seller": ("crm", "erp"),
    "warehouse": ("erp",),
    "manager": ("crm", "erp", "bi"),
    "admin": ("crm", "erp", "bi", "admin"),
}


def get_modules_for_role(role: str) -> list[Module]:
    """Return the modules a role may use. Unknown roles get no access."""
    return list(ROLE_MODULES.get(role, ()))
