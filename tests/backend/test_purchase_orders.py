"""
Tests for purchase order API endpoints and the backlog purchase-order link.
"""
import pytest

import mock_data


@pytest.fixture(autouse=True)
def clean_purchase_orders():
    """Empty the shared purchase order list after each test.

    Only 4 backlog items exist and each may have one PO, so tests must not
    leak orders into each other. Clear in place, never rebind the list.
    """
    yield
    mock_data.purchase_orders.clear()


def _po_payload(backlog_item_id="1", **overrides):
    payload = {
        "backlog_item_id": backlog_item_id,
        "supplier_name": "Acme Supply",
        "quantity": 350,
        "unit_cost": 6.4,
        "expected_delivery_date": "2025-11-01",
        "notes": "Rush",
    }
    payload.update(overrides)
    return payload


class TestPurchaseOrderEndpoints:
    """Test suite for purchase order endpoints."""

    def test_create_purchase_order(self, client):
        """Test the happy path: server sets id, status and created date."""
        response = client.post("/api/purchase-orders", json=_po_payload())
        assert response.status_code == 201

        po = response.json()
        assert po["id"].startswith("PO-")
        assert po["backlog_item_id"] == "1"
        assert po["supplier_name"] == "Acme Supply"
        assert po["quantity"] == 350
        assert po["status"] == "Pending"
        assert "T" in po["created_date"]

    def test_get_purchase_order_by_backlog_item(self, client):
        """Test fetching a created purchase order by its backlog item id."""
        created = client.post("/api/purchase-orders", json=_po_payload("2")).json()

        response = client.get("/api/purchase-orders/2")
        assert response.status_code == 200
        assert response.json()["id"] == created["id"]

    def test_get_purchase_order_missing(self, client):
        """Test fetching a purchase order for an item that has none."""
        response = client.get("/api/purchase-orders/3")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_purchase_order_unknown_backlog_item(self, client):
        """Test that an unknown backlog item is rejected."""
        response = client.post("/api/purchase-orders", json=_po_payload("nope"))
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_purchase_order_duplicate(self, client):
        """Test that a backlog item can only have one purchase order."""
        assert client.post("/api/purchase-orders", json=_po_payload("4")).status_code == 201

        response = client.post("/api/purchase-orders", json=_po_payload("4"))
        assert response.status_code == 409
        assert "already" in response.json()["detail"].lower()

    @pytest.mark.parametrize("overrides", [
        {"quantity": 0},
        {"quantity": -5},
        {"unit_cost": 0},
        {"unit_cost": -1},
        {"supplier_name": ""},
    ])
    def test_create_purchase_order_invalid(self, client, overrides):
        """Test that non-positive quantity/cost and a blank supplier fail validation."""
        response = client.post("/api/purchase-orders", json=_po_payload(**overrides))
        assert response.status_code == 422

    def test_backlog_links_to_purchase_order(self, client):
        """Test that backlog items expose the PO id the dashboard switches on."""
        before = {b["id"]: b for b in client.get("/api/backlog").json()}
        assert before["1"]["has_purchase_order"] is False
        assert before["1"]["purchase_order_id"] is None

        po = client.post("/api/purchase-orders", json=_po_payload("1")).json()

        after = {b["id"]: b for b in client.get("/api/backlog").json()}
        assert after["1"]["has_purchase_order"] is True
        assert after["1"]["purchase_order_id"] == po["id"]
        # Other items are untouched
        assert after["2"]["purchase_order_id"] is None
