"""
Tests for the task endpoints.
"""
import pytest

from mock_data import tasks


@pytest.fixture(autouse=True)
def clear_tasks():
    # Tasks live in a module-level list, so reset it between tests
    tasks.clear()
    yield
    tasks.clear()


def create(client, title="Review stock"):
    return client.post("/api/tasks", json={"title": title, "priority": "high", "dueDate": "2025-12-01"})


class TestTasks:
    def test_create_and_list_newest_first(self, client):
        first = create(client, "first").json()
        second = create(client, "second").json()
        assert first["status"] == "pending"
        assert [t["title"] for t in client.get("/api/tasks").json()] == ["second", "first"]
        assert second["id"] != first["id"]

    def test_ids_are_prefixed_to_avoid_demo_task_collisions(self, client):
        assert create(client).json()["id"].startswith("api-")

    def test_empty_title_rejected(self, client):
        assert create(client, "   ").status_code == 400

    def test_toggle_flips_status_both_ways(self, client):
        task_id = create(client).json()["id"]
        assert client.patch(f"/api/tasks/{task_id}").json()["status"] == "completed"
        assert client.patch(f"/api/tasks/{task_id}").json()["status"] == "pending"

    def test_delete_removes_task(self, client):
        task_id = create(client).json()["id"]
        assert client.delete(f"/api/tasks/{task_id}").status_code == 200
        assert client.get("/api/tasks").json() == []

    def test_ids_not_reused_after_delete(self, client):
        first = create(client, "a").json()["id"]
        second = create(client, "b").json()["id"]
        client.delete(f"/api/tasks/{first}")
        third = create(client, "c").json()["id"]
        assert third not in (first, second)

    def test_unknown_task_returns_404(self, client):
        assert client.patch("/api/tasks/nope").status_code == 404
        assert client.delete("/api/tasks/nope").status_code == 404
