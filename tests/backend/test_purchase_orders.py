"""
Tests for purchase order API endpoints.

Purchase orders live in memory and each backlog item can have only one, so
tests pick a backlog item that has no purchase order yet instead of a fixed id.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def restore_purchase_orders():
    """Each test creates purchase orders, and a backlog item can only have one.
    Restoring the in-memory list keeps tests independent and avoids running out of free items."""
    saved = list(main.purchase_orders)
    yield
    main.purchase_orders[:] = saved


def free_backlog_item(client):
    """Return a backlog item without a purchase order, or skip if none is left."""
    items = client.get("/api/backlog").json()
    free = [i for i in items if not i["has_purchase_order"]]
    if not free:
        pytest.skip("every backlog item already has a purchase order")
    return free[0]


def po_payload(backlog_item_id, **overrides):
    payload = {
        "backlog_item_id": backlog_item_id,
        "supplier_name": "Acme Components",
        "quantity": 50,
        "unit_cost": 12.5,
        "expected_delivery_date": "2026-12-30",
        "notes": "Rush order",
    }
    payload.update(overrides)
    return payload


class TestPurchaseOrdersEndpoints:
    """Test suite for purchase-order endpoints."""

    def test_get_purchase_orders(self, client):
        """Test listing purchase orders returns a list."""
        response = client.get("/api/purchase-orders")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_create_purchase_order(self, client):
        """Test creating a purchase order returns it with generated fields."""
        item = free_backlog_item(client)

        response = client.post("/api/purchase-orders", json=po_payload(item["id"]))
        assert response.status_code == 201

        po = response.json()
        for field in ["id", "backlog_item_id", "supplier_name", "quantity", "unit_cost",
                      "expected_delivery_date", "status", "created_date", "notes"]:
            assert field in po
        assert po["id"].startswith("PO-")
        assert po["backlog_item_id"] == item["id"]
        assert po["quantity"] == 50
        assert po["unit_cost"] == 12.5
        assert po["status"] == "Pending"

    def test_created_purchase_order_is_listed_and_flags_backlog(self, client):
        """Test a created PO shows in the list and marks the backlog item."""
        item = free_backlog_item(client)
        po = client.post("/api/purchase-orders", json=po_payload(item["id"])).json()

        listed = client.get("/api/purchase-orders").json()
        assert any(p["id"] == po["id"] for p in listed)

        backlog = client.get("/api/backlog").json()
        flagged = next(i for i in backlog if i["id"] == item["id"])
        assert flagged["has_purchase_order"] is True

    def test_backlog_exposes_purchase_order_id(self, client):
        """Test the backlog carries the PO id so the UI can show View PO after a reload."""
        item = free_backlog_item(client)
        assert item["purchase_order_id"] is None

        po = client.post("/api/purchase-orders", json=po_payload(item["id"])).json()

        backlog = client.get("/api/backlog").json()
        flagged = next(i for i in backlog if i["id"] == item["id"])
        assert flagged["purchase_order_id"] == po["id"]

    def test_get_purchase_order_for_backlog_item(self, client):
        """Test fetching the purchase order of a backlog item."""
        item = free_backlog_item(client)
        po = client.post("/api/purchase-orders", json=po_payload(item["id"])).json()

        response = client.get(f"/api/purchase-orders/{item['id']}")
        assert response.status_code == 200
        assert response.json()["id"] == po["id"]

    def test_get_purchase_order_for_item_without_one(self, client):
        """Test a backlog item with no purchase order returns 404."""
        item = free_backlog_item(client)
        response = client.get(f"/api/purchase-orders/{item['id']}")
        assert response.status_code == 404
        assert "no purchase order" in response.json()["detail"].lower()

    def test_duplicate_purchase_order_rejected(self, client):
        """Test a backlog item can't get a second purchase order."""
        item = free_backlog_item(client)
        first = client.post("/api/purchase-orders", json=po_payload(item["id"]))
        assert first.status_code == 201

        second = client.post("/api/purchase-orders", json=po_payload(item["id"]))
        assert second.status_code == 409
        assert "already" in second.json()["detail"].lower()

    def test_create_purchase_order_unknown_backlog_item(self, client):
        """Test a purchase order for a nonexistent backlog item."""
        response = client.post("/api/purchase-orders", json=po_payload("nonexistent-999"))
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_purchase_order_invalid_quantity(self, client):
        """Test zero and negative quantities are rejected."""
        item = free_backlog_item(client)
        for quantity in (0, -5):
            response = client.post(
                "/api/purchase-orders", json=po_payload(item["id"], quantity=quantity)
            )
            assert response.status_code == 400

    def test_create_purchase_order_negative_unit_cost(self, client):
        """Test a negative unit cost is rejected."""
        item = free_backlog_item(client)
        response = client.post(
            "/api/purchase-orders", json=po_payload(item["id"], unit_cost=-1)
        )
        assert response.status_code == 400

    def test_create_purchase_order_missing_field(self, client):
        """Test a missing required field is a validation error."""
        response = client.post("/api/purchase-orders", json={"backlog_item_id": "1"})
        assert response.status_code == 422
