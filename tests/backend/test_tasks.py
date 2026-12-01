"""
Tests for task API endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def reset_tasks():
    """Tasks are module-level state in main.py; isolate each test."""
    saved = list(main.tasks)
    main.tasks.clear()
    yield
    main.tasks[:] = saved


def create(client, **overrides):
    payload = {"title": "Count stock in bay 4", "priority": "high", "dueDate": "2025-10-20"}
    payload.update(overrides)
    return client.post("/api/tasks", json=payload)


class TestTaskEndpoints:
    """Test suite for task-related endpoints."""

    def test_get_all_tasks_empty(self, client):
        """Test that there are no server tasks before any are created."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_task(self, client):
        """Test creating a task returns it with camelCase fields."""
        response = create(client)
        assert response.status_code == 201

        task = response.json()
        assert isinstance(task["id"], str)
        assert task["title"] == "Count stock in bay 4"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2025-10-20"
        assert task["status"] == "pending"
        assert "due_date" not in task

    def test_create_task_ids_do_not_clash_with_client_mock_ids(self, client):
        """Test that server ids can never equal the client's integer mock ids 1-4."""
        task = create(client).json()
        assert task["id"] not in {"1", "2", "3", "4"}
        assert not isinstance(task["id"], int)

    def test_created_tasks_listed_newest_first(self, client):
        """Test that GET returns created tasks, newest first."""
        first = create(client, title="First").json()
        second = create(client, title="Second").json()

        data = client.get("/api/tasks").json()
        assert [t["id"] for t in data] == [second["id"], first["id"]]

    def test_create_task_trims_title(self, client):
        """Test that surrounding whitespace is removed from titles."""
        task = create(client, title="  Padded  ").json()
        assert task["title"] == "Padded"

    def test_create_task_blank_title(self, client):
        """Test that a whitespace-only title is rejected like other validation errors."""
        response = create(client, title="   ")
        assert response.status_code == 422
        assert "detail" in response.json()

    @pytest.mark.parametrize("field,value", [
        ("title", ""),
        ("priority", "urgent"),
        ("dueDate", "not-a-date"),
    ])
    def test_create_task_invalid_input(self, client, field, value):
        """Test that invalid fields are rejected with 422."""
        response = create(client, **{field: value})
        assert response.status_code == 422

    def test_create_task_missing_due_date(self, client):
        """Test that dueDate is required."""
        response = client.post("/api/tasks", json={"title": "No date"})
        assert response.status_code == 422

    def test_toggle_task(self, client):
        """Test that PATCH flips status pending -> completed -> pending."""
        task_id = create(client).json()["id"]

        response = client.patch(f"/api/tasks/{task_id}")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"

        response = client.patch(f"/api/tasks/{task_id}")
        assert response.json()["status"] == "pending"

    def test_toggle_persists(self, client):
        """Test that the toggled status is visible in the task list."""
        task_id = create(client).json()["id"]
        client.patch(f"/api/tasks/{task_id}")

        data = client.get("/api/tasks").json()
        assert data[0]["status"] == "completed"

    def test_delete_task(self, client):
        """Test deleting a task removes it and returns it."""
        task_id = create(client).json()["id"]

        response = client.delete(f"/api/tasks/{task_id}")
        assert response.status_code == 200
        assert response.json()["id"] == task_id
        assert client.get("/api/tasks").json() == []

    def test_toggle_nonexistent_task(self, client):
        """Test toggling a task that doesn't exist."""
        response = client.patch("/api/tasks/nonexistent-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_delete_nonexistent_task(self, client):
        """Test deleting a task that doesn't exist."""
        response = client.delete("/api/tasks/nonexistent-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
