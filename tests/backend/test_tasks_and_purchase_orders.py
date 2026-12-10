"""
Tests for task and purchase order API endpoints.
"""
import itertools

import pytest

import main


@pytest.fixture(autouse=True)
def reset_in_memory_state():
    """Tasks and purchase orders live in module memory, so reset them around each test."""
    original_pos = list(main.purchase_orders)
    main.tasks.clear()
    main.task_numbers = itertools.count(1)
    yield
    main.tasks.clear()
    main.task_numbers = itertools.count(1)
    main.purchase_orders[:] = original_pos


@pytest.fixture
def backlog_item(client):
    """A backlog item that has no purchase order yet."""
    items = client.get("/api/backlog").json()
    return next(b for b in items if not b["has_purchase_order"])


def po_payload(backlog_item_id, **overrides):
    payload = {
        "backlog_item_id": backlog_item_id,
        "supplier_name": "Acme Supply",
        "quantity": 100,
        "unit_cost": 12.5,
        "expected_delivery_date": "2026-01-15",
        "notes": "Rush",
    }
    payload.update(overrides)
    return payload


class TestTaskEndpoints:
    """Test suite for /api/tasks."""

    def test_get_tasks_empty(self, client):
        """Test that no tasks exist before any are created."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_task(self, client):
        """Test creating a task returns it as pending."""
        response = client.post("/api/tasks", json={"title": " Count bins ", "priority": "high", "dueDate": "2026-01-05"})
        assert response.status_code == 201

        task = response.json()
        assert task["id"] == "task-1"
        assert task["title"] == "Count bins"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2026-01-05"
        assert task["status"] == "pending"

    def test_get_tasks_newest_first(self, client):
        """Test that tasks are listed newest first."""
        client.post("/api/tasks", json={"title": "First", "dueDate": "2026-01-05"})
        client.post("/api/tasks", json={"title": "Second", "dueDate": "2026-01-06"})

        titles = [t["title"] for t in client.get("/api/tasks").json()]
        assert titles == ["Second", "First"]

    @pytest.mark.parametrize("body", [
        {"title": "", "dueDate": "2026-01-05"},
        {"title": "x" * 201, "dueDate": "2026-01-05"},
        {"title": "Valid", "dueDate": "not-a-date"},
        {"title": "Valid", "dueDate": "2026-01-05", "priority": "urgent"},
        {"dueDate": "2026-01-05"},
    ])
    def test_create_task_invalid(self, client, body):
        """Test that invalid task bodies are rejected."""
        response = client.post("/api/tasks", json=body)
        assert response.status_code == 422

    def test_create_task_blank_title(self, client):
        """Test that a whitespace-only title is rejected."""
        response = client.post("/api/tasks", json={"title": "   ", "dueDate": "2026-01-05"})
        assert response.status_code == 400

    def test_create_task_limit(self, client, monkeypatch):
        """Test that the in-memory task list is capped."""
        monkeypatch.setattr(main, "MAX_TASKS", 1)
        assert client.post("/api/tasks", json={"title": "One", "dueDate": "2026-01-05"}).status_code == 201
        response = client.post("/api/tasks", json={"title": "Two", "dueDate": "2026-01-05"})
        assert response.status_code == 400

    def test_toggle_task(self, client):
        """Test toggling a task to completed and back."""
        task_id = client.post("/api/tasks", json={"title": "T", "dueDate": "2026-01-05"}).json()["id"]

        response = client.patch(f"/api/tasks/{task_id}")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"

        response = client.patch(f"/api/tasks/{task_id}")
        assert response.json()["status"] == "pending"

    def test_delete_task(self, client):
        """Test deleting a task removes it."""
        task_id = client.post("/api/tasks", json={"title": "T", "dueDate": "2026-01-05"}).json()["id"]

        response = client.delete(f"/api/tasks/{task_id}")
        assert response.status_code == 204
        assert client.get("/api/tasks").json() == []

    @pytest.mark.parametrize("method", ["patch", "delete"])
    def test_nonexistent_task(self, client, method):
        """Test that toggling or deleting an unknown task returns 404."""
        response = getattr(client, method)("/api/tasks/task-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()


class TestPurchaseOrderEndpoints:
    """Test suite for /api/purchase-orders."""

    def test_backlog_includes_purchase_order_id(self, client):
        """Test that backlog items expose purchase_order_id."""
        for item in client.get("/api/backlog").json():
            assert "purchase_order_id" in item
            assert item["has_purchase_order"] == (item["purchase_order_id"] is not None)

    def test_create_purchase_order(self, client, backlog_item):
        """Test creating a purchase order for a backlog item."""
        response = client.post("/api/purchase-orders", json=po_payload(backlog_item["id"]))
        assert response.status_code == 201

        po = response.json()
        assert po["backlog_item_id"] == backlog_item["id"]
        assert po["supplier_name"] == "Acme Supply"
        assert po["quantity"] == 100
        assert abs(po["unit_cost"] - 12.5) < 0.01
        assert po["expected_delivery_date"] == "2026-01-15"
        assert po["status"] == "Pending"
        assert "T" in po["created_date"]

    def test_created_purchase_order_shows_on_backlog(self, client, backlog_item):
        """Test that the backlog reflects a newly created purchase order."""
        po_id = client.post("/api/purchase-orders", json=po_payload(backlog_item["id"])).json()["id"]

        item = next(b for b in client.get("/api/backlog").json() if b["id"] == backlog_item["id"])
        assert item["has_purchase_order"] is True
        assert item["purchase_order_id"] == po_id

    def test_get_purchase_order_by_backlog_item(self, client, backlog_item):
        """Test fetching a purchase order by its backlog item ID."""
        po_id = client.post("/api/purchase-orders", json=po_payload(backlog_item["id"])).json()["id"]

        response = client.get(f"/api/purchase-orders/{backlog_item['id']}")
        assert response.status_code == 200
        assert response.json()["id"] == po_id

    def test_get_nonexistent_purchase_order(self, client, backlog_item):
        """Test that a backlog item without a PO returns 404."""
        response = client.get(f"/api/purchase-orders/{backlog_item['id']}")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_purchase_order_duplicate(self, client, backlog_item):
        """Test that a second PO for the same backlog item is rejected."""
        client.post("/api/purchase-orders", json=po_payload(backlog_item["id"]))
        response = client.post("/api/purchase-orders", json=po_payload(backlog_item["id"]))
        assert response.status_code == 409

    def test_create_purchase_order_unknown_backlog_item(self, client):
        """Test that an unknown backlog item returns 404."""
        response = client.post("/api/purchase-orders", json=po_payload("nonexistent-999"))
        assert response.status_code == 404

    @pytest.mark.parametrize("overrides", [
        {"supplier_name": ""},
        {"supplier_name": "x" * 101},
        {"quantity": 0},
        {"quantity": 10 ** 300},
        {"unit_cost": 0},
        {"unit_cost": 2_000_000},
        {"expected_delivery_date": "15/01/2026"},
        {"notes": "x" * 501},
    ])
    def test_create_purchase_order_invalid(self, client, backlog_item, overrides):
        """Test that out-of-range or malformed fields are rejected with 422, never 500."""
        response = client.post("/api/purchase-orders", json=po_payload(backlog_item["id"], **overrides))
        assert response.status_code == 422
