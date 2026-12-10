"""
Tests for the in-memory task endpoints (/api/tasks).
"""
import pytest


@pytest.fixture
def created_task(client):
    """Create a task and delete it again after the test."""
    response = client.post(
        "/api/tasks",
        json={"title": "Test task", "priority": "high", "dueDate": "2026-12-20"},
    )
    assert response.status_code == 201
    task = response.json()
    yield task
    client.delete(f"/api/tasks/{task['id']}")


class TestTaskEndpoints:
    """Test suite for task endpoints."""

    def test_get_tasks(self, client):
        """GET /api/tasks returns a list."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_create_task(self, client, created_task):
        """POST /api/tasks creates a pending task with the given fields."""
        assert created_task["title"] == "Test task"
        assert created_task["priority"] == "high"
        assert created_task["dueDate"] == "2026-12-20"
        assert created_task["status"] == "pending"
        assert created_task["id"] > 1000  # does not collide with mock task ids

        response = client.get("/api/tasks")
        assert any(t["id"] == created_task["id"] for t in response.json())

    def test_create_task_defaults_priority(self, client):
        """Priority defaults to medium when omitted."""
        response = client.post(
            "/api/tasks", json={"title": "No priority", "dueDate": "2026-12-21"}
        )
        assert response.status_code == 201
        assert response.json()["priority"] == "medium"
        client.delete(f"/api/tasks/{response.json()['id']}")

    def test_create_task_invalid_priority(self, client):
        """Invalid priority is rejected with 422."""
        response = client.post(
            "/api/tasks",
            json={"title": "Bad", "priority": "urgent", "dueDate": "2026-12-20"},
        )
        assert response.status_code == 422

    def test_toggle_task(self, client, created_task):
        """PATCH flips status between pending and completed."""
        task_id = created_task["id"]

        response = client.patch(f"/api/tasks/{task_id}")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"

        response = client.patch(f"/api/tasks/{task_id}")
        assert response.json()["status"] == "pending"

    def test_toggle_missing_task(self, client):
        """PATCH on an unknown id returns 404."""
        response = client.patch("/api/tasks/999999")
        assert response.status_code == 404

    def test_delete_task(self, client, created_task):
        """DELETE removes the task; a second delete returns 404."""
        task_id = created_task["id"]

        response = client.delete(f"/api/tasks/{task_id}")
        assert response.status_code == 200

        response = client.get("/api/tasks")
        assert all(t["id"] != task_id for t in response.json())

        response = client.delete(f"/api/tasks/{task_id}")
        assert response.status_code == 404
