"""Tests for the restock order endpoints (POST/GET /api/restock-orders)."""
import pytest
from datetime import date

from mock_data import restock_orders, inventory_items


@pytest.fixture(autouse=True)
def clear_restock_orders():
    # restock_orders is module-level state shared across requests and tests.
    # Clear it before and after each test so orders never leak between tests.
    restock_orders.clear()
    yield
    restock_orders.clear()


def _inventory_by_sku(sku):
    return next(i for i in inventory_items if i["sku"] == sku)


class TestRestockOrderEndpoints:
    """Tests for restock order submission and listing"""

    def test_get_restock_orders_empty(self, client):
        response = client.get("/api/restock-orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_restock_order_success(self, client):
        response = client.post("/api/restock-orders", json={
            "items": [
                {"sku": "WDG-001", "quantity": 10},
                {"sku": "GSK-203", "quantity": 4},
            ]
        })
        assert response.status_code == 201
        data = response.json()

        assert isinstance(data["id"], str)
        assert data["order_number"] == "RST-0001"
        assert data["status"] == "Submitted"
        assert len(data["items"]) == 2

        # Cost is computed server-side from inventory unit_cost
        wdg = _inventory_by_sku("WDG-001")
        gsk = _inventory_by_sku("GSK-203")
        expected_total = round(wdg["unit_cost"] * 10 + gsk["unit_cost"] * 4, 2)
        assert abs(data["total_cost"] - expected_total) < 0.01

        # Order lead time is the slowest item's lead time
        expected_lead = max(wdg["lead_time_days"], gsk["lead_time_days"])
        assert data["lead_time_days"] == expected_lead

        expected_delivery = date.fromisoformat(data["expected_delivery"])
        submitted = date.fromisoformat(data["submitted_at"][:10])
        assert (expected_delivery - submitted).days == expected_lead

    def test_created_order_appears_in_list_newest_first(self, client):
        client.post("/api/restock-orders", json={"items": [{"sku": "FLT-405", "quantity": 1}]})
        client.post("/api/restock-orders", json={"items": [{"sku": "VLV-506", "quantity": 1}]})

        response = client.get("/api/restock-orders")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]["order_number"] == "RST-0002"
        assert data[1]["order_number"] == "RST-0001"

    def test_create_within_budget_succeeds(self, client):
        response = client.post("/api/restock-orders", json={
            "items": [{"sku": "FLT-405", "quantity": 10}],  # 82.00 total
            "budget": 100.0,
        })
        assert response.status_code == 201

    def test_create_over_budget_rejected(self, client):
        response = client.post("/api/restock-orders", json={
            "items": [{"sku": "CTL-330", "quantity": 5}],  # 640.00 total
            "budget": 100.0,
        })
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()
        assert client.get("/api/restock-orders").json() == []

    def test_create_empty_items_rejected(self, client):
        response = client.post("/api/restock-orders", json={"items": []})
        assert response.status_code == 400

    def test_create_zero_quantity_rejected(self, client):
        response = client.post("/api/restock-orders", json={
            "items": [{"sku": "WDG-001", "quantity": 0}]
        })
        assert response.status_code == 400

    def test_create_duplicate_sku_rejected(self, client):
        response = client.post("/api/restock-orders", json={
            "items": [
                {"sku": "WDG-001", "quantity": 1},
                {"sku": "WDG-001", "quantity": 2},
            ]
        })
        assert response.status_code == 400

    def test_create_unknown_sku_not_found(self, client):
        response = client.post("/api/restock-orders", json={
            "items": [{"sku": "NOPE-999", "quantity": 1}]
        })
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_missing_items_field_validation_error(self, client):
        response = client.post("/api/restock-orders", json={})
        assert response.status_code == 422

    def test_inventory_still_valid_with_lead_time(self, client):
        response = client.get("/api/inventory")
        assert response.status_code == 200
        by_sku = {i["sku"]: i for i in response.json()}
        assert by_sku["WDG-001"]["lead_time_days"] == 14
        # Items without lead time data serialize as null, not an error
        assert by_sku["PCB-001"]["lead_time_days"] is None
