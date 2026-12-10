"""
Tests for purchase order API endpoints (raising POs against backlog items).
"""
from datetime import date, timedelta

import pytest

import main


@pytest.fixture(autouse=True)
def reset_purchase_orders():
    """POs live in a module-level list; restore it in place so tests stay independent."""
    snapshot = list(main.purchase_orders)
    yield
    main.purchase_orders[:] = snapshot


@pytest.fixture
def backlog_item_id(client):
    """ID of a backlog item that has no purchase order yet."""
    items = client.get("/api/backlog").json()
    free = [i for i in items if not i["has_purchase_order"]]
    assert free, "need at least one backlog item without a PO"
    return free[0]["id"]


def po_payload(backlog_item_id, **overrides):
    payload = {
        "backlog_item_id": backlog_item_id,
        "supplier_name": "Acme Components",
        "quantity": 350,
        "unit_cost": 12.5,
        "expected_delivery_date": (date.today() + timedelta(days=14)).isoformat(),
        "notes": "Expedite if possible",
    }
    payload.update(overrides)
    return payload


class TestPurchaseOrderEndpoints:
    """Test suite for purchase order endpoints."""

    def test_get_all_purchase_orders(self, client):
        """Test listing purchase orders."""
        response = client.get("/api/purchase-orders")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_create_purchase_order(self, client, backlog_item_id):
        """Test creating a PO sets server-side fields."""
        response = client.post("/api/purchase-orders", json=po_payload(backlog_item_id))
        assert response.status_code == 201

        po = response.json()
        assert po["id"].startswith("PO-")
        assert po["backlog_item_id"] == backlog_item_id
        assert po["supplier_name"] == "Acme Components"
        assert po["quantity"] == 350
        assert po["status"] == "pending"
        assert po["created_date"] == date.today().isoformat()
        assert po["notes"] == "Expedite if possible"

    def test_get_purchase_order_by_backlog_item(self, client, backlog_item_id):
        """Test fetching a created PO by its backlog item ID."""
        created = client.post("/api/purchase-orders", json=po_payload(backlog_item_id)).json()

        response = client.get(f"/api/purchase-orders/{backlog_item_id}")
        assert response.status_code == 200
        assert response.json() == created

    def test_backlog_reflects_created_purchase_order(self, client, backlog_item_id):
        """Test that the backlog exposes the PO flag and ID after creation."""
        created = client.post("/api/purchase-orders", json=po_payload(backlog_item_id)).json()

        items = {i["id"]: i for i in client.get("/api/backlog").json()}
        assert items[backlog_item_id]["has_purchase_order"] is True
        assert items[backlog_item_id]["purchase_order_id"] == created["id"]

    def test_get_nonexistent_purchase_order(self, client):
        """Test fetching a PO for a backlog item that has none."""
        response = client.get("/api/purchase-orders/nonexistent-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_purchase_order_unknown_backlog_item(self, client):
        """Test creating a PO for a backlog item that doesn't exist."""
        response = client.post("/api/purchase-orders", json=po_payload("nonexistent-999"))
        assert response.status_code == 404

    def test_create_duplicate_purchase_order(self, client, backlog_item_id):
        """Test that a backlog item can only have one PO."""
        assert client.post("/api/purchase-orders", json=po_payload(backlog_item_id)).status_code == 201
        response = client.post("/api/purchase-orders", json=po_payload(backlog_item_id))
        assert response.status_code == 409

    @pytest.mark.parametrize("overrides", [
        {"quantity": 0},
        {"quantity": -5},
        {"unit_cost": -1},
        {"supplier_name": ""},
    ])
    def test_create_purchase_order_invalid_fields(self, client, backlog_item_id, overrides):
        """Test that schema validation rejects bad quantities, costs and suppliers."""
        response = client.post("/api/purchase-orders", json=po_payload(backlog_item_id, **overrides))
        assert response.status_code == 422

    @pytest.mark.parametrize("overrides", [
        {"supplier_name": "   "},
        {"expected_delivery_date": "15/01/2030"},
        {"expected_delivery_date": (date.today() - timedelta(days=1)).isoformat()},
    ])
    def test_create_purchase_order_bad_input(self, client, backlog_item_id, overrides):
        """Test blank suppliers, malformed dates and past dates are rejected."""
        response = client.post("/api/purchase-orders", json=po_payload(backlog_item_id, **overrides))
        assert response.status_code == 400

    def test_failed_create_does_not_store_po(self, client, backlog_item_id):
        """Test that a rejected request leaves no PO behind."""
        client.post("/api/purchase-orders", json=po_payload(backlog_item_id, expected_delivery_date="bad"))
        assert client.get(f"/api/purchase-orders/{backlog_item_id}").status_code == 404
