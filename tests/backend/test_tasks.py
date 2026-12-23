"""
Tests for the /api/tasks endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def reset_tasks():
    """Clear the in-memory task list and id counter so each test starts empty."""
    main.tasks.clear()
    main.task_sequence = 0
    yield
    main.tasks.clear()
    main.task_sequence = 0


def new_task(client, title="Check stock levels", priority="high", due="2026-01-15"):
    response = client.post("/api/tasks", json={"title": title, "priority": priority, "dueDate": due})
    assert response.status_code == 201
    return response.json()


class TestCreateTask:
    """POST /api/tasks."""

    def test_creates_pending_task_with_string_id(self, client):
        task = new_task(client)

        assert task["id"] == "T-0001"
        assert task["title"] == "Check stock levels"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2026-01-15"
        assert task["status"] == "pending"

    def test_title_is_trimmed(self, client):
        task = new_task(client, title="  Review orders  ")
        assert task["title"] == "Review orders"

    def test_blank_title_is_rejected(self, client):
        response = client.post("/api/tasks", json={"title": "   ", "priority": "low", "dueDate": "2026-01-15"})
        assert response.status_code == 422

    def test_unknown_priority_is_rejected(self, client):
        response = client.post("/api/tasks", json={"title": "x", "priority": "urgent", "dueDate": "2026-01-15"})
        assert response.status_code == 422

    def test_invalid_due_date_is_rejected(self, client):
        response = client.post("/api/tasks", json={"title": "x", "priority": "low", "dueDate": "not-a-date"})
        assert response.status_code == 422

    def test_ids_are_unique_after_delete(self, client):
        first = new_task(client)
        client.delete(f"/api/tasks/{first['id']}")
        second = new_task(client)

        assert second["id"] != first["id"]


class TestListTasks:
    """GET /api/tasks."""

    def test_empty_list_when_no_tasks(self, client):
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert response.json() == []

    def test_newest_first(self, client):
        first = new_task(client, title="First")
        second = new_task(client, title="Second")

        ids = [t["id"] for t in client.get("/api/tasks").json()]
        assert ids == [second["id"], first["id"]]


class TestToggleTask:
    """PATCH /api/tasks/{task_id}."""

    def test_flips_pending_to_completed_and_back(self, client):
        task = new_task(client)

        done = client.patch(f"/api/tasks/{task['id']}")
        assert done.status_code == 200
        assert done.json()["status"] == "completed"

        undone = client.patch(f"/api/tasks/{task['id']}")
        assert undone.json()["status"] == "pending"

    def test_unknown_id_returns_404(self, client):
        response = client.patch("/api/tasks/T-9999")
        assert response.status_code == 404


class TestDeleteTask:
    """DELETE /api/tasks/{task_id}."""

    def test_removes_task(self, client):
        task = new_task(client)

        response = client.delete(f"/api/tasks/{task['id']}")
        assert response.status_code == 200
        assert response.json() == {"id": task["id"], "deleted": True}
        assert client.get("/api/tasks").json() == []

    def test_unknown_id_returns_404(self, client):
        response = client.delete("/api/tasks/T-9999")
        assert response.status_code == 404
