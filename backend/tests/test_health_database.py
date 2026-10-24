from fastapi.testclient import TestClient

from app.main import app
from tests.support import FakeSupabaseClient, set_database

client = TestClient(app)


def test_database_health_ok():
    set_database(FakeSupabaseClient(rows=[]))

    response = client.get("/api/health/database")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_database_health_returns_503_when_query_fails():
    set_database(FakeSupabaseClient(error=RuntimeError("connection refused")))

    response = client.get("/api/health/database")

    assert response.status_code == 503
    assert response.json()["detail"] == "Database connection failed"
    assert "connection refused" not in response.text
