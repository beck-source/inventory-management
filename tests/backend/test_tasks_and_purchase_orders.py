"""
Tests for task and purchase-order API endpoints.
"""
import pytest

import mock_data


@pytest.fixture(autouse=True)
def reset_runtime_state():
    """Tasks and POs live in module-level lists; restore them so tests stay independent."""
    tasks_before = list(mock_data.tasks)
    pos_before = list(mock_data.purchase_orders)
    yield
    mock_data.tasks[:] = tasks_before
    mock_data.purchase_orders[:] = pos_before


def _task_payload(**overrides):
    payload = {"title": "Check Q4 stock", "priority": "high", "dueDate": "2025-12-01"}
    payload.update(overrides)
    return payload


def _po_payload(backlog_item_id, **overrides):
    payload = {
        "backlog_item_id": backlog_item_id,
        "supplier_name": "Acme Supply",
        "quantity": 100,
        "unit_cost": 12.5,
        "expected_delivery_date": "2025-12-20",
        "notes": "Rush",
    }
    payload.update(overrides)
    return payload


@pytest.fixture
def backlog_item_id(client):
    """An existing backlog item without a purchase order."""
    items = client.get("/api/backlog").json()
    return next(i["id"] for i in items if not i["has_purchase_order"])


class TestTaskEndpoints:
    """Test suite for task endpoints."""

    def test_get_tasks_initially_empty(self, client):
        """Test listing tasks when none were created."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_task(self, client):
        """Test creating a task returns 201 and a pending task."""
        response = client.post("/api/tasks", json=_task_payload())
        assert response.status_code == 201

        task = response.json()
        assert task["title"] == "Check Q4 stock"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2025-12-01"
        assert task["status"] == "pending"
        assert task["id"].startswith("api-task-")

    def test_created_tasks_listed_newest_first(self, client):
        """Test that the list endpoint returns the newest task first."""
        client.post("/api/tasks", json=_task_payload(title="first"))
        client.post("/api/tasks", json=_task_payload(title="second"))

        titles = [t["title"] for t in client.get("/api/tasks").json()]
        assert titles == ["second", "first"]

    def test_create_task_rejects_blank_title(self, client):
        """Test that a whitespace-only title is rejected."""
        response = client.post("/api/tasks", json=_task_payload(title="   "))
        assert response.status_code == 400

    def test_create_task_rejects_invalid_priority(self, client):
        """Test that an unknown priority fails validation."""
        response = client.post("/api/tasks", json=_task_payload(priority="urgent"))
        assert response.status_code == 422

    def test_task_ids_not_reused_after_delete(self, client):
        """Test that deleting a task does not make its id reusable."""
        first = client.post("/api/tasks", json=_task_payload(title="a")).json()
        second = client.post("/api/tasks", json=_task_payload(title="b")).json()
        client.delete(f"/api/tasks/{first['id']}")
        third = client.post("/api/tasks", json=_task_payload(title="c")).json()

        assert third["id"] not in (first["id"], second["id"])

    def test_toggle_task(self, client):
        """Test toggling a task flips pending and completed."""
        task = client.post("/api/tasks", json=_task_payload()).json()

        response = client.patch(f"/api/tasks/{task['id']}")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"

        response = client.patch(f"/api/tasks/{task['id']}")
        assert response.json()["status"] == "pending"

    def test_toggle_nonexistent_task(self, client):
        """Test toggling a task that doesn't exist."""
        response = client.patch("/api/tasks/nonexistent-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_delete_task(self, client):
        """Test deleting a task removes it from the list."""
        task = client.post("/api/tasks", json=_task_payload()).json()

        response = client.delete(f"/api/tasks/{task['id']}")
        assert response.status_code == 200
        assert client.get("/api/tasks").json() == []

    def test_delete_nonexistent_task(self, client):
        """Test deleting a task that doesn't exist."""
        response = client.delete("/api/tasks/nonexistent-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()


class TestPurchaseOrderEndpoints:
    """Test suite for purchase-order endpoints."""

    def test_create_purchase_order(self, client, backlog_item_id):
        """Test creating a purchase order for a backlog item."""
        response = client.post("/api/purchase-orders", json=_po_payload(backlog_item_id))
        assert response.status_code == 201

        po = response.json()
        assert po["id"].startswith("PO-")
        assert po["backlog_item_id"] == backlog_item_id
        assert po["supplier_name"] == "Acme Supply"
        assert po["quantity"] == 100
        assert po["unit_cost"] == 12.5
        assert po["status"] == "Pending"
        assert len(po["created_date"]) == 10  # YYYY-MM-DD

    def test_create_purchase_order_flags_backlog_item(self, client, backlog_item_id):
        """Test that /api/backlog reports the new PO."""
        client.post("/api/purchase-orders", json=_po_payload(backlog_item_id))

        items = {i["id"]: i for i in client.get("/api/backlog").json()}
        assert items[backlog_item_id]["has_purchase_order"] is True

    def test_get_purchase_order_by_backlog_item(self, client, backlog_item_id):
        """Test fetching a PO by its backlog item id."""
        created = client.post("/api/purchase-orders", json=_po_payload(backlog_item_id)).json()

        response = client.get(f"/api/purchase-orders/{backlog_item_id}")
        assert response.status_code == 200
        assert response.json()["id"] == created["id"]

    def test_get_purchase_order_without_po(self, client, backlog_item_id):
        """Test fetching a PO for a backlog item that has none."""
        response = client.get(f"/api/purchase-orders/{backlog_item_id}")
        assert response.status_code == 404
        assert "no purchase order" in response.json()["detail"].lower()

    def test_create_purchase_order_unknown_backlog_item(self, client):
        """Test creating a PO for an unknown backlog item."""
        response = client.post("/api/purchase-orders", json=_po_payload("nonexistent-999"))
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_duplicate_purchase_order(self, client, backlog_item_id):
        """Test that a backlog item cannot get two purchase orders."""
        client.post("/api/purchase-orders", json=_po_payload(backlog_item_id))
        response = client.post("/api/purchase-orders", json=_po_payload(backlog_item_id))
        assert response.status_code == 409

    @pytest.mark.parametrize("field,value", [("quantity", 0), ("unit_cost", 0), ("unit_cost", -1)])
    def test_create_purchase_order_rejects_non_positive_values(
        self, client, backlog_item_id, field, value
    ):
        """Test that zero or negative quantity/unit cost are rejected."""
        response = client.post(
            "/api/purchase-orders", json=_po_payload(backlog_item_id, **{field: value})
        )
        assert response.status_code == 400

    def test_create_purchase_order_missing_fields(self, client, backlog_item_id):
        """Test that missing required fields fail validation."""
        response = client.post("/api/purchase-orders", json={"backlog_item_id": backlog_item_id})
        assert response.status_code == 422
