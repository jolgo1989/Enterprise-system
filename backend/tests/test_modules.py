import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.authorization import get_modules_for_role
from tests.support import auth_header, make_token, set_profile

client = TestClient(app)

MODULES = ["crm", "erp", "bi"]

# Expected HTTP status for each role on each module.
ACCESS_MATRIX = {
    "pending": {"crm": 403, "erp": 403, "bi": 403},
    "seller": {"crm": 200, "erp": 200, "bi": 403},
    "warehouse": {"crm": 403, "erp": 200, "bi": 403},
    "manager": {"crm": 200, "erp": 200, "bi": 200},
    "admin": {"crm": 200, "erp": 200, "bi": 200},
}

CASES = [
    (role, module, expected)
    for role, modules in ACCESS_MATRIX.items()
    for module, expected in modules.items()
]


@pytest.mark.parametrize(("role", "module", "expected"), CASES)
def test_module_access_by_role(private_key, role, module, expected):
    set_profile(role)

    response = client.get(
        f"/api/{module}/status", headers=auth_header(make_token(private_key))
    )

    assert response.status_code == expected


@pytest.mark.parametrize("module", MODULES)
def test_modules_require_authentication(private_key, module):
    response = client.get(f"/api/{module}/status")

    assert response.status_code == 401


def test_allowed_module_returns_its_status(private_key):
    set_profile("seller")

    response = client.get(
        "/api/crm/status", headers=auth_header(make_token(private_key))
    )

    assert response.json() == {"module": "crm", "status": "available"}


def test_forbidden_module_does_not_leak_data(private_key):
    set_profile("warehouse")

    response = client.get(
        "/api/bi/status", headers=auth_header(make_token(private_key))
    )

    assert response.status_code == 403
    assert response.json() == {"detail": "You do not have access to this module"}


def test_unknown_role_gets_no_modules():
    assert get_modules_for_role("something-else") == []


def test_admin_role_includes_admin_module():
    assert "admin" in get_modules_for_role("admin")
    assert "admin" not in get_modules_for_role("manager")
