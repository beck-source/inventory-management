"""
Tests for task API endpoints (GET/POST/PATCH/DELETE /api/tasks).
"""
import pytest

import mock_data


@pytest.fixture(autouse=True)
def clean_tasks():
    """Empty the shared in-memory task list after each test.

    The list lives for the whole test process, so clearing it in place
    (not rebinding) keeps tests independent of each other.
    """
    yield
    mock_data.tasks.clear()


def _new_task(client, **overrides):
    payload = {"title": "Check Q4 stock", "priority": "high", "dueDate": "2025-10-08"}
    payload.update(overrides)
    return client.post("/api/tasks", json=payload)


class TestTaskEndpoints:
    """Test suite for task endpoints."""

    def test_get_tasks_empty(self, client):
        """Test that the list starts empty."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_task(self, client):
        """Test creating a task returns it as pending with a string id."""
        response = _new_task(client)
        assert response.status_code == 201

        task = response.json()
        assert task["title"] == "Check Q4 stock"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2025-10-08"
        assert task["status"] == "pending"
        # The client tells mock tasks (numeric ids) from API tasks by id type
        assert isinstance(task["id"], str)
        assert not task["id"].isdigit()

        assert task["id"] in [t["id"] for t in client.get("/api/tasks").json()]

    def test_create_task_trims_title(self, client):
        """Test that surrounding whitespace is stripped from the title."""
        response = _new_task(client, title="  Approve orders  ")
        assert response.status_code == 201
        assert response.json()["title"] == "Approve orders"

    def test_tasks_newest_first(self, client):
        """Test that the newest task is listed first."""
        first = _new_task(client, title="first").json()
        second = _new_task(client, title="second").json()

        ids = [t["id"] for t in client.get("/api/tasks").json()]
        assert ids == [second["id"], first["id"]]

    @pytest.mark.parametrize("overrides", [
        {"title": ""},
        {"title": "   "},
        {"priority": "urgent"},
    ])
    def test_create_task_invalid(self, client, overrides):
        """Test that blank titles and unknown priorities fail validation."""
        assert _new_task(client, **overrides).status_code == 422

    def test_toggle_task(self, client):
        """Test that toggling flips pending and completed both ways."""
        task_id = _new_task(client).json()["id"]

        first = client.patch(f"/api/tasks/{task_id}")
        assert first.status_code == 200
        assert first.json()["status"] == "completed"

        second = client.patch(f"/api/tasks/{task_id}")
        assert second.json()["status"] == "pending"

    def test_toggle_unknown_task(self, client):
        """Test toggling a task that does not exist."""
        response = client.patch("/api/tasks/task-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_delete_task(self, client):
        """Test deleting a task removes it."""
        task_id = _new_task(client).json()["id"]

        response = client.delete(f"/api/tasks/{task_id}")
        assert response.status_code == 200
        assert response.json()["id"] == task_id
        assert task_id not in [t["id"] for t in client.get("/api/tasks").json()]

        assert client.delete(f"/api/tasks/{task_id}").status_code == 404

    def test_ids_not_reused_after_delete(self, client):
        """Test that deleting a task never causes a live id to be reused."""
        first = _new_task(client, title="a").json()
        second = _new_task(client, title="b").json()
        client.delete(f"/api/tasks/{first['id']}")

        third = _new_task(client, title="c").json()
        assert third["id"] not in (first["id"], second["id"])
