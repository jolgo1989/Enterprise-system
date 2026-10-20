import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_db_admin
from app.main import app

client = TestClient(app)


class FakeQuery:
    def __init__(self, error: Exception | None = None):
        self.error = error

    def select(self, *args, **kwargs):
        return self

    def limit(self, *args, **kwargs):
        return self

    def execute(self):
        if self.error:
            raise self.error
        return object()


class FakeSupabaseClient:
    def __init__(self, error: Exception | None = None):
        self.error = error

    def table(self, name: str):
        return FakeQuery(self.error)


@pytest.fixture(autouse=True)
def clear_overrides():
    yield
    app.dependency_overrides.clear()


def test_database_health_ok():
    app.dependency_overrides[get_db_admin] = lambda: FakeSupabaseClient()

    response = client.get("/api/health/database")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_database_health_returns_503_when_query_fails():
    app.dependency_overrides[get_db_admin] = lambda: FakeSupabaseClient(
        error=RuntimeError("connection refused")
    )

    response = client.get("/api/health/database")

    assert response.status_code == 503
    assert response.json()["detail"] == "Database connection failed"
    assert "connection refused" not in response.text
