import os

# Tests must never use real credentials: these values override any local .env file.
# They must be set before the application is imported.
os.environ["SUPABASE_URL"] = "https://test-project.supabase.co"
os.environ["SUPABASE_SECRET_KEY"] = "sb_secret_test_key_not_real"

import pytest  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import ec  # noqa: E402

from app.main import app  # noqa: E402
from tests.support import FakeJWKClient  # noqa: E402


@pytest.fixture(autouse=True)
def clear_dependency_overrides():
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def private_key(monkeypatch):
    """A fresh signing key; the backend is told to trust exactly its public half."""
    key = ec.generate_private_key(ec.SECP256R1())
    monkeypatch.setattr(
        "app.core.security._get_jwks_client",
        lambda url: FakeJWKClient(key.public_key()),
    )
    return key
