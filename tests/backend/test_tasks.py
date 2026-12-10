"""
Tests for tasks API endpoints.

Tasks live in memory and are shared across tests in a session, so every test
creates its own task and asserts relative to it instead of on absolute counts.
"""
import pytest


def create_task(client, **overrides):
    payload = {"title": "Check Q4 stock levels", "priority": "high", "dueDate": "2026-12-20"}
    payload.update(overrides)
    return client.post("/api/tasks", json=payload)


class TestTasksEndpoints:
    """Test suite for task-related endpoints."""

    def test_get_tasks(self, client):
        """Test listing tasks returns a list."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_create_task(self, client):
        """Test creating a task returns it as pending with the right structure."""
        response = create_task(client)
        assert response.status_code == 201

        task = response.json()
        for field in ["id", "title", "priority", "dueDate", "status"]:
            assert field in task
        assert isinstance(task["id"], int)
        assert task["title"] == "Check Q4 stock levels"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2026-12-20"
        assert task["status"] == "pending"

    def test_created_task_id_does_not_collide_with_mock_tasks(self, client):
        """The frontend tells mock tasks apart by small integer ids."""
        task = create_task(client).json()
        assert task["id"] >= 1000

    def test_created_task_appears_in_list(self, client):
        """Test a created task is returned by the list endpoint."""
        task = create_task(client, title="Listed task").json()

        tasks = client.get("/api/tasks").json()
        assert any(t["id"] == task["id"] for t in tasks)

    def test_create_task_trims_title(self, client):
        """Test surrounding whitespace is removed from the title."""
        task = create_task(client, title="  Trim me  ").json()
        assert task["title"] == "Trim me"

    def test_create_task_empty_title(self, client):
        """Test a blank title is rejected."""
        response = create_task(client, title="   ")
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_create_task_invalid_priority(self, client):
        """Test an unknown priority is rejected."""
        response = create_task(client, priority="urgent")
        assert response.status_code == 400
        assert "priority" in response.json()["detail"].lower()

    def test_create_task_missing_due_date(self, client):
        """Test a missing required field is a validation error."""
        response = client.post("/api/tasks", json={"title": "No date"})
        assert response.status_code == 422

    def test_toggle_task(self, client):
        """Test toggling flips pending -> completed -> pending."""
        task = create_task(client).json()

        response = client.patch(f"/api/tasks/{task['id']}")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"

        response = client.patch(f"/api/tasks/{task['id']}")
        assert response.json()["status"] == "pending"

    def test_toggle_nonexistent_task(self, client):
        """Test toggling a task that doesn't exist."""
        response = client.patch("/api/tasks/999999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_delete_task(self, client):
        """Test deleting a task removes it from the list."""
        task = create_task(client).json()

        response = client.delete(f"/api/tasks/{task['id']}")
        assert response.status_code == 200

        tasks = client.get("/api/tasks").json()
        assert all(t["id"] != task["id"] for t in tasks)

    def test_delete_nonexistent_task(self, client):
        """Test deleting a task that doesn't exist."""
        response = client.delete("/api/tasks/999999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
