def _create(client, **fields):
    payload = {"title": "Write report", **fields}
    return client.post("/tasks", json=payload)


# ---------- success cases ----------

def test_create_task_returns_201(client):
    response = client.post("/tasks", json={"title": "Write report"})

    assert response.status_code == 201
    body = response.json()
    assert body["id"] == 1
    assert body["title"] == "Write report"
    assert body["status"] == "todo"


def test_title_is_trimmed(client):
    response = _create(client, title="  Write report  ")

    assert response.status_code == 201
    assert response.json()["title"] == "Write report"


def test_list_tasks(client):
    _create(client)
    _create(client, title="Second")

    response = client.get("/tasks")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_patch_status_changes_only_status(client):
    _create(client, description="Q4 numbers")

    response = client.patch("/tasks/1", json={"status": "done"})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "done"
    assert body["title"] == "Write report"
    assert body["description"] == "Q4 numbers"


def test_delete_returns_204_then_get_returns_404(client):
    _create(client)

    assert client.delete("/tasks/1").status_code == 204
    assert client.get("/tasks/1").status_code == 404


# ---------- failure cases ----------

def test_invalid_status_is_rejected(client):
    response = client.post(
        "/tasks", json={"title": "Write report", "status": "invalid"}
    )

    assert response.status_code == 422


def test_blank_title_is_rejected(client):
    assert _create(client, title="   ").status_code == 422


def test_too_long_title_is_rejected(client):
    assert _create(client, title="x" * 201).status_code == 422


def test_too_long_description_is_rejected(client):
    assert _create(client, description="x" * 2001).status_code == 422


def test_null_status_on_create_is_rejected(client):
    assert _create(client, status=None).status_code == 422


def test_unknown_id_returns_404_on_get_patch_delete(client):
    assert client.get("/tasks/999").status_code == 404
    assert client.patch("/tasks/999", json={"status": "done"}).status_code == 404
    assert client.delete("/tasks/999").status_code == 404


def test_non_positive_id_is_rejected(client):
    assert client.get("/tasks/0").status_code == 422
    assert client.get("/tasks/-1").status_code == 422


def test_client_cannot_set_id_on_create(client):
    assert _create(client, id=999).status_code == 422


def test_unknown_field_is_rejected(client):
    assert _create(client, owner="mallory").status_code == 422


def test_patch_null_title_is_rejected(client):
    _create(client)

    assert client.patch("/tasks/1", json={"title": None}).status_code == 422


def test_patch_null_status_is_rejected(client):
    _create(client)

    assert client.patch("/tasks/1", json={"status": None}).status_code == 422