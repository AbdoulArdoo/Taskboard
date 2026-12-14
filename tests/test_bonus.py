import logging

from tests.conftest import API_KEY


def test_huge_title_is_rejected(client):
    response = client.post("/tasks", json={"title": "x" * 100_000})
    assert response.status_code == 422


def test_huge_description_is_rejected(client):
    response = client.post(
        "/tasks", json={"title": "ok", "description": "x" * 100_000}
    )
    assert response.status_code == 422


def test_delete_writes_audit_log(client, caplog):
    client.post("/tasks", json={"title": "Write report"})
    with caplog.at_level(logging.INFO, logger="taskboard.audit"):
        response = client.delete("/tasks/1")
    assert response.status_code == 204
    audit = [r for r in caplog.records if r.name == "taskboard.audit"]
    assert len(audit) == 1
    assert "task deleted id=1" in audit[0].getMessage()
    assert API_KEY not in caplog.text


def test_malformed_json_returns_safe_error(client):
    response = client.post(
        "/tasks",
        content="{not json",
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert "Traceback" not in response.text
    assert API_KEY not in response.text
