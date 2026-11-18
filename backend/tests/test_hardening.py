import re

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import app, create_app

client = TestClient(app)

SOME_UUID = "11111111-1111-4111-8111-111111111111"

# The ONLY routes that may answer without a token. Anything new must be added here on purpose.
PUBLIC_ROUTES = {
    ("get", "/api/health"),
    ("get", "/api/health/database"),
}


def all_routes():
    """Every (method, path) the API publishes, read from its own OpenAPI schema."""
    schema = app.openapi()
    return [
        (method, path)
        for path, operations in schema["paths"].items()
        for method in operations
        if method in {"get", "post", "put", "patch", "delete"}
    ]


def concrete(path: str) -> str:
    return re.sub(r"\{[^}]+\}", SOME_UUID, path)


PROTECTED = [route for route in all_routes() if route not in PUBLIC_ROUTES]


# ---- every route is protected ----


def test_there_are_many_protected_routes():
    # Guards the guard: if the route list came back empty, the checks below would pass for nothing.
    assert len(PROTECTED) >= 20


def test_the_public_routes_really_exist():
    assert PUBLIC_ROUTES <= set(all_routes())


@pytest.mark.parametrize(("method", "path"), PROTECTED)
def test_no_route_answers_without_a_token(method, path):
    response = client.request(
        method, concrete(path), json={} if method != "get" else None
    )

    assert response.status_code == 401, (
        f"{method.upper()} {path} answered {response.status_code}"
    )


@pytest.mark.parametrize(("method", "path"), PROTECTED)
def test_no_route_accepts_a_garbage_token(method, path):
    response = client.request(
        method,
        concrete(path),
        headers={"Authorization": "Bearer not-a-real-token"},
        json={} if method != "get" else None,
    )

    assert response.status_code == 401, (
        f"{method.upper()} {path} answered {response.status_code}"
    )


# ---- CORS ----


def test_an_allowed_origin_gets_cors_headers():
    response = client.get("/api/health", headers={"Origin": "http://localhost:5500"})

    assert response.headers["access-control-allow-origin"] == "http://localhost:5500"


def test_an_unknown_origin_gets_no_cors_headers():
    response = client.get("/api/health", headers={"Origin": "https://evil.example"})

    assert "access-control-allow-origin" not in response.headers


def test_a_preflight_from_an_unknown_origin_is_refused():
    response = client.options(
        "/api/crm/customers",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "DELETE",
            "Access-Control-Request-Headers": "authorization",
        },
    )

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


# ---- headers ----


def test_every_answer_carries_the_security_headers():
    for response in (
        client.get("/api/health"),
        client.get("/api/me"),
    ):  # one OK, one 401
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "DENY"
        assert response.headers["referrer-policy"] == "no-referrer"
        assert response.headers["cache-control"] == "no-store"


# ---- production settings ----


def production_settings(**changes):
    values = {
        "environment": "production",
        "cors_origins": "https://app.example.com",
        "supabase_url": "https://abc.supabase.co",
        "supabase_secret_key": "sb_secret_production_value",
    }
    values.update(changes)
    return Settings(_env_file=None, **values)


def test_production_hides_the_interactive_docs_and_the_schema():
    production = TestClient(create_app(production_settings()))

    for path in ("/docs", "/redoc", "/openapi.json"):
        assert production.get(path).status_code == 404
    assert production.get("/api/health").status_code == 200


def test_development_keeps_the_docs():
    assert client.get("/docs").status_code == 200


def test_valid_production_settings_are_accepted():
    production_settings().validate_for_environment()


@pytest.mark.parametrize(
    "changes",
    [
        {"supabase_url": ""},
        {"supabase_url": "http://abc.supabase.co"},
        {"supabase_secret_key": ""},
        {"cors_origins": ""},
        {"cors_origins": "*"},
        {"cors_origins": "http://localhost:5500"},
        {"cors_origins": "https://app.example.com,http://insecure.example.com"},
    ],
)
def test_unsafe_production_settings_stop_the_app(changes):
    with pytest.raises(RuntimeError, match="Unsafe production settings"):
        create_app(production_settings(**changes))


def test_the_error_never_contains_the_secret_key():
    with pytest.raises(RuntimeError) as error:
        create_app(production_settings(cors_origins="*"))

    assert "sb_secret_production_value" not in str(error.value)


def test_development_does_not_need_production_settings():
    Settings(_env_file=None, environment="development").validate_for_environment()
