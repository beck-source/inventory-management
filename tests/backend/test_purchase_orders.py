"""
Tests for the purchase order endpoints.
"""
import pytest

from mock_data import purchase_orders


@pytest.fixture(autouse=True)
def clear_purchase_orders():
    # Purchase orders live in a module-level list, so reset it between tests
    purchase_orders.clear()
    yield
    purchase_orders.clear()


def po_payload(backlog_item_id="1", **overrides):
    payload = {
        "backlog_item_id": backlog_item_id,
        "supplier_name": "Acme Supply",
        "quantity": 350,
        "unit_cost": 12.5,
        "expected_delivery_date": "2025-11-01",
        "notes": "Rush",
    }
    payload.update(overrides)
    return payload


class TestCreatePurchaseOrder:
    def test_create_returns_201_with_generated_fields(self, client):
        response = client.post("/api/purchase-orders", json=po_payload())
        assert response.status_code == 201
        po = response.json()
        assert po["id"] == "PO-1"
        assert po["status"] == "Ordered"
        assert po["backlog_item_id"] == "1"

    def test_unknown_backlog_item_returns_404(self, client):
        assert client.post("/api/purchase-orders", json=po_payload("does-not-exist")).status_code == 404

    def test_duplicate_po_for_same_backlog_item_rejected(self, client):
        client.post("/api/purchase-orders", json=po_payload())
        assert client.post("/api/purchase-orders", json=po_payload()).status_code == 400

    @pytest.mark.parametrize("field", ["quantity", "unit_cost"])
    def test_non_positive_values_rejected(self, client, field):
        assert client.post("/api/purchase-orders", json=po_payload(**{field: 0})).status_code == 400


class TestGetPurchaseOrder:
    def test_get_by_backlog_item(self, client):
        client.post("/api/purchase-orders", json=po_payload())
        response = client.get("/api/purchase-orders/1")
        assert response.status_code == 200
        assert response.json()["supplier_name"] == "Acme Supply"

    def test_get_missing_returns_404(self, client):
        assert client.get("/api/purchase-orders/1").status_code == 404

    def test_backlog_reports_purchase_order(self, client):
        before = {i["id"]: i for i in client.get("/api/backlog").json()}
        assert before["1"]["has_purchase_order"] is False
        assert before["1"]["purchase_order_id"] is None

        client.post("/api/purchase-orders", json=po_payload())
        after = {i["id"]: i for i in client.get("/api/backlog").json()}
        assert after["1"]["has_purchase_order"] is True
        assert after["1"]["purchase_order_id"] == "PO-1"
        assert after["2"]["has_purchase_order"] is False
