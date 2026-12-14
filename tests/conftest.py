import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers import tasks

# Fake key, written here on purpose: it is not a secret.
API_KEY = "test-key-not-a-secret"


@pytest.fixture(autouse=True)
def clean_storage():
    tasks.reset_storage()
    yield
    tasks.reset_storage()


@pytest.fixture(autouse=True)
def api_key_env(monkeypatch):
    """Every test runs with a known, fake API key configured."""
    monkeypatch.setenv("TASKBOARD_API_KEY", API_KEY)


@pytest.fixture
def client() -> TestClient:
    """A client that sends the right key on every request."""
    c = TestClient(app)
    c.headers.update({"X-API-Key": API_KEY})
    return c


@pytest.fixture
def anonymous_client() -> TestClient:
    """A client that sends no key at all."""
    return TestClient(app)
