"""
Tests for task and purchase order API endpoints.
"""
from datetime import date, timedelta

import pytest

TASK_PAYLOAD = {"title": "Review shortages", "priority": "high", "dueDate": "2026-12-10"}


def _po_payload(backlog_item_id, **overrides):
    payload = {
        "backlog_item_id": backlog_item_id,
        "supplier_name": "Acme Supply",
        "quantity": 100,
        "unit_cost": 12.5,
        # Relative to today: a hard-coded date would start failing once it passes,
        # because the endpoint rejects past delivery dates.
        "expected_delivery_date": (date.today() + timedelta(days=30)).isoformat(),
        "notes": "rush",
    }
    payload.update(overrides)
    return payload


class TestTasksEndpoints:
    """Test suite for task endpoints."""

    def test_get_tasks_returns_list(self, client):
        """Test getting tasks returns a list."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_create_task(self, client):
        """Test creating a task returns a pending task with the client's shape."""
        response = client.post("/api/tasks", json=TASK_PAYLOAD)
        assert response.status_code == 201

        task = response.json()
        assert task["id"].startswith("api-task-")
        assert task["title"] == TASK_PAYLOAD["title"]
        assert task["priority"] == "high"
        assert task["dueDate"] == "2026-12-10"
        assert task["status"] == "pending"

        # Newly created task is listed
        listed_ids = [t["id"] for t in client.get("/api/tasks").json()]
        assert task["id"] in listed_ids

    def test_create_task_blank_title(self, client):
        """Test a blank title is rejected."""
        response = client.post("/api/tasks", json={**TASK_PAYLOAD, "title": "   "})
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_create_task_missing_fields(self, client):
        """Test missing required fields fail validation."""
        response = client.post("/api/tasks", json={"title": "No due date"})
        assert response.status_code == 422

    def test_toggle_task(self, client):
        """Test toggling a task flips pending and completed."""
        task_id = client.post("/api/tasks", json=TASK_PAYLOAD).json()["id"]

        response = client.patch(f"/api/tasks/{task_id}")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"

        response = client.patch(f"/api/tasks/{task_id}")
        assert response.json()["status"] == "pending"

    def test_delete_task(self, client):
        """Test deleting a task removes it from the list."""
        task_id = client.post("/api/tasks", json=TASK_PAYLOAD).json()["id"]

        response = client.delete(f"/api/tasks/{task_id}")
        assert response.status_code == 200

        listed_ids = [t["id"] for t in client.get("/api/tasks").json()]
        assert task_id not in listed_ids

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


class TestPurchaseOrderEndpoints:
    """Test suite for purchase order endpoints."""

    def test_create_and_get_purchase_order(self, client):
        """Test creating a PO, then fetching it and seeing it reflected in the backlog."""
        backlog = client.get("/api/backlog").json()
        item = next(b for b in backlog if not b["has_purchase_order"])

        response = client.post("/api/purchase-orders", json=_po_payload(item["id"]))
        assert response.status_code == 201

        po = response.json()
        assert po["backlog_item_id"] == item["id"]
        assert po["supplier_name"] == "Acme Supply"
        assert po["quantity"] == 100
        assert po["unit_cost"] == 12.5
        assert po["status"] == "Pending"
        assert po["id"]

        response = client.get(f"/api/purchase-orders/{item['id']}")
        assert response.status_code == 200
        assert response.json()["id"] == po["id"]

        updated = next(b for b in client.get("/api/backlog").json() if b["id"] == item["id"])
        assert updated["has_purchase_order"] is True

    def test_create_duplicate_purchase_order(self, client):
        """Test a backlog item can only have one PO."""
        backlog = client.get("/api/backlog").json()
        item = next(b for b in backlog if not b["has_purchase_order"])

        assert client.post("/api/purchase-orders", json=_po_payload(item["id"])).status_code == 201
        response = client.post("/api/purchase-orders", json=_po_payload(item["id"]))
        assert response.status_code == 400
        assert "already" in response.json()["detail"].lower()

    def test_create_purchase_order_unknown_backlog_item(self, client):
        """Test creating a PO for a nonexistent backlog item."""
        response = client.post("/api/purchase-orders", json=_po_payload("nonexistent-999"))
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.parametrize("overrides", [
        {"quantity": 0},
        {"quantity": -5},
        {"unit_cost": 0},
        {"supplier_name": "  "},
    ])
    def test_create_purchase_order_invalid_values(self, client, overrides):
        """Test non-positive numbers and blank supplier are rejected."""
        backlog = client.get("/api/backlog").json()
        item = next(b for b in backlog if not b["has_purchase_order"])

        response = client.post("/api/purchase-orders", json=_po_payload(item["id"], **overrides))
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_create_purchase_order_past_delivery_date(self, client):
        """Test a delivery date before today is rejected."""
        backlog = client.get("/api/backlog").json()
        item = next(b for b in backlog if not b["has_purchase_order"])
        yesterday = (date.today() - timedelta(days=1)).isoformat()

        response = client.post(
            "/api/purchase-orders",
            json=_po_payload(item["id"], expected_delivery_date=yesterday),
        )
        assert response.status_code == 400
        assert "past" in response.json()["detail"].lower()

        # A rejected PO must not consume the backlog item's single PO slot
        updated = next(b for b in client.get("/api/backlog").json() if b["id"] == item["id"])
        assert updated["has_purchase_order"] is False

    def test_create_purchase_order_delivery_date_today_allowed(self, client):
        """Test today is the boundary: delivery today is accepted."""
        backlog = client.get("/api/backlog").json()
        item = next(b for b in backlog if not b["has_purchase_order"])

        response = client.post(
            "/api/purchase-orders",
            json=_po_payload(item["id"], expected_delivery_date=date.today().isoformat()),
        )
        assert response.status_code == 201

    @pytest.mark.parametrize("bad_date", ["not-a-date", "2026-13-45", "12/20/2026", ""])
    def test_create_purchase_order_malformed_delivery_date(self, client, bad_date):
        """Test malformed delivery dates are rejected with 400 rather than a server error."""
        backlog = client.get("/api/backlog").json()
        item = next(b for b in backlog if not b["has_purchase_order"])

        response = client.post(
            "/api/purchase-orders",
            json=_po_payload(item["id"], expected_delivery_date=bad_date),
        )
        assert response.status_code == 400
        assert "valid date" in response.json()["detail"].lower()

    def test_create_purchase_order_missing_fields(self, client):
        """Test missing required fields fail validation."""
        response = client.post("/api/purchase-orders", json={"backlog_item_id": "1"})
        assert response.status_code == 422

    def test_get_nonexistent_purchase_order(self, client):
        """Test getting a PO that doesn't exist."""
        response = client.get("/api/purchase-orders/nonexistent-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
