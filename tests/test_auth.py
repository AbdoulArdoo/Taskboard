from tests.conftest import API_KEY


def test_missing_key_is_rejected(anonymous_client):
    response = anonymous_client.get("/tasks")
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "ApiKey"


def test_valid_key_is_accepted(client):
    response = client.get("/tasks")
    assert response.status_code == 200


def test_wrong_key_is_rejected(anonymous_client):
    response = anonymous_client.get("/tasks", headers={"X-API-Key": "wrong-key"})
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "ApiKey"


def test_health_is_public(anonymous_client):
    response = anonymous_client.get("/health")
    assert response.status_code == 200


def test_fails_closed_without_configured_key(client, monkeypatch):
    monkeypatch.delenv("TASKBOARD_API_KEY")
    response = client.get("/tasks")
    assert response.status_code == 503
    assert client.headers["X-API-Key"] == API_KEY
