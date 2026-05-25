"""Tests for task CRUD endpoints."""


def test_create_task(client, auth_headers):
    response = client.post(
        "/api/tasks/",
        json={"title": "Test Task", "description": "A test task", "priority": "high"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Test Task"
    assert data["priority"] == "high"
    assert data["status"] == "pending"


def test_list_tasks(client, auth_headers):
    client.post("/api/tasks/", json={"title": "Task 1"}, headers=auth_headers)
    client.post("/api/tasks/", json={"title": "Task 2"}, headers=auth_headers)

    response = client.get("/api/tasks/", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2
    assert len(data["tasks"]) == 2


def test_get_task(client, auth_headers):
    create_resp = client.post("/api/tasks/", json={"title": "Get Me"}, headers=auth_headers)
    task_id = create_resp.json()["id"]

    response = client.get(f"/api/tasks/{task_id}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["title"] == "Get Me"


def test_get_task_not_found(client, auth_headers):
    response = client.get("/api/tasks/9999", headers=auth_headers)
    assert response.status_code == 404


def test_update_task(client, auth_headers):
    create_resp = client.post("/api/tasks/", json={"title": "Update Me"}, headers=auth_headers)
    task_id = create_resp.json()["id"]

    response = client.put(
        f"/api/tasks/{task_id}",
        json={"title": "Updated Title", "status": "completed"},
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Updated Title"
    assert data["status"] == "completed"
    assert data["completed_at"] is not None


def test_delete_task(client, auth_headers):
    create_resp = client.post("/api/tasks/", json={"title": "Delete Me"}, headers=auth_headers)
    task_id = create_resp.json()["id"]

    response = client.delete(f"/api/tasks/{task_id}", headers=auth_headers)
    assert response.status_code == 204

    get_resp = client.get(f"/api/tasks/{task_id}", headers=auth_headers)
    assert get_resp.status_code == 404


def test_filter_tasks_by_status(client, auth_headers):
    client.post("/api/tasks/", json={"title": "Pending", "status": "pending"}, headers=auth_headers)
    client.post("/api/tasks/", json={"title": "Done", "status": "completed"}, headers=auth_headers)

    response = client.get("/api/tasks/?status=pending", headers=auth_headers)
    data = response.json()
    assert data["total"] == 1
    assert data["tasks"][0]["title"] == "Pending"


def test_filter_tasks_by_priority(client, auth_headers):
    client.post("/api/tasks/", json={"title": "High", "priority": "high"}, headers=auth_headers)
    client.post("/api/tasks/", json={"title": "Low", "priority": "low"}, headers=auth_headers)

    response = client.get("/api/tasks/?priority=high", headers=auth_headers)
    data = response.json()
    assert data["total"] == 1
    assert data["tasks"][0]["title"] == "High"


def test_pagination(client, auth_headers):
    for i in range(15):
        client.post("/api/tasks/", json={"title": f"Task {i}"}, headers=auth_headers)

    response = client.get("/api/tasks/?page=2&page_size=5", headers=auth_headers)
    data = response.json()
    assert data["total"] == 15
    assert data["page"] == 2
    assert data["page_size"] == 5
    assert len(data["tasks"]) == 5
