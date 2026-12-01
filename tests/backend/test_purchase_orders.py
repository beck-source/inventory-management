"""
Tests for purchase order API endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def reset_purchase_orders():
    """purchase_orders is shared module state (also read by /api/backlog); isolate each test."""
    saved = list(main.purchase_orders)
    yield
    main.purchase_orders[:] = saved


@pytest.fixture
def backlog_item_id(client):
    """A backlog item that has no purchase order yet."""
    items = client.get("/api/backlog").json()
    candidates = [item for item in items if not item["has_purchase_order"]]
    assert candidates, "Need at least one backlog item without a purchase order"
    return candidates[0]["id"]


def po_payload(backlog_item_id, **overrides):
    payload = {
        "backlog_item_id": backlog_item_id,
        "supplier_name": "Acme Components",
        "quantity": 250,
        "unit_cost": 12.5,
        "expected_delivery_date": "2025-11-01",
        "notes": "Expedite",
    }
    payload.update(overrides)
    return payload


class TestPurchaseOrderEndpoints:
    """Test suite for purchase order endpoints."""

    def test_create_purchase_order(self, client, backlog_item_id):
        """Test creating a purchase order."""
        response = client.post("/api/purchase-orders", json=po_payload(backlog_item_id))
        assert response.status_code == 201

        po = response.json()
        assert po["id"].startswith("PO-")
        assert po["backlog_item_id"] == backlog_item_id
        assert po["supplier_name"] == "Acme Components"
        assert po["quantity"] == 250
        assert abs(po["unit_cost"] - 12.5) < 0.01
        assert po["expected_delivery_date"] == "2025-11-01"
        assert po["notes"] == "Expedite"
        assert po["status"] == "Pending"
        assert "T" in po["created_date"]

    def test_create_purchase_order_without_notes(self, client, backlog_item_id):
        """Test that notes are optional."""
        payload = po_payload(backlog_item_id)
        del payload["notes"]
        response = client.post("/api/purchase-orders", json=payload)
        assert response.status_code == 201
        assert response.json()["notes"] is None

    def test_create_purchase_order_normalises_text(self, client, backlog_item_id):
        """Test that supplier name is trimmed and blank notes become null."""
        payload = po_payload(backlog_item_id, supplier_name="  Acme  ", notes="   ")
        po = client.post("/api/purchase-orders", json=payload).json()
        assert po["supplier_name"] == "Acme"
        assert po["notes"] is None

    def test_get_purchase_order_by_backlog_item(self, client, backlog_item_id):
        """Test fetching a created purchase order by its backlog item id."""
        created = client.post("/api/purchase-orders", json=po_payload(backlog_item_id)).json()

        response = client.get(f"/api/purchase-orders/{backlog_item_id}")
        assert response.status_code == 200
        assert response.json() == created

    def test_backlog_reflects_new_purchase_order(self, client, backlog_item_id):
        """Test that /api/backlog marks the item once a PO exists."""
        client.post("/api/purchase-orders", json=po_payload(backlog_item_id))

        items = client.get("/api/backlog").json()
        item = next(i for i in items if i["id"] == backlog_item_id)
        assert item["has_purchase_order"] is True

    def test_duplicate_purchase_order_rejected(self, client, backlog_item_id):
        """Test that a second PO for the same backlog item returns 409."""
        client.post("/api/purchase-orders", json=po_payload(backlog_item_id))

        response = client.post("/api/purchase-orders", json=po_payload(backlog_item_id))
        assert response.status_code == 409
        assert "detail" in response.json()

    def test_create_purchase_order_nonexistent_backlog_item(self, client):
        """Test creating a PO for a backlog item that doesn't exist."""
        response = client.post("/api/purchase-orders", json=po_payload("nonexistent-999"))
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.parametrize("field,value", [
        ("quantity", 0),
        ("quantity", -5),
        ("unit_cost", -1),
        ("supplier_name", ""),
        ("supplier_name", "   "),
        ("expected_delivery_date", "garbage"),
        ("expected_delivery_date", "2025-13-45"),
    ])
    def test_create_purchase_order_invalid_input(self, client, backlog_item_id, field, value):
        """Test that invalid quantities, costs and supplier names are rejected."""
        response = client.post("/api/purchase-orders", json=po_payload(backlog_item_id, **{field: value}))
        assert response.status_code == 422

    def test_get_nonexistent_purchase_order(self, client):
        """Test getting a PO for a backlog item that has none."""
        response = client.get("/api/purchase-orders/nonexistent-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
