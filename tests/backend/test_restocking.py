"""
Tests for restock order API endpoints.
"""
import pytest


@pytest.fixture
def forecasts(client):
    return {f["item_sku"]: f for f in client.get("/api/demand").json()}


def _item(forecast, quantity=1):
    return {
        "sku": forecast["item_sku"],
        "name": forecast["item_name"],
        "quantity": quantity,
        "unit_cost": forecast["unit_cost"],
    }


class TestRestockOrderEndpoints:
    """Test suite for restock order endpoints."""

    def test_create_restock_order(self, client, forecasts):
        """Test submitting a valid restock order."""
        item = _item(forecasts["WDG-001"], 10)
        response = client.post("/api/restock-orders", json={"items": [item], "budget": 100000})
        assert response.status_code == 200

        order = response.json()
        assert order["order_number"].startswith("RST-")
        assert order["status"] == "Submitted"
        assert abs(order["total_cost"] - 10 * item["unit_cost"]) < 0.01
        assert order["items"][0]["sku"] == "WDG-001"
        assert "T" in order["submitted_at"]
        assert "T" in order["expected_delivery"]

    def test_lead_time_is_max_of_item_lead_times(self, client, forecasts):
        """Test that the longest-lead-time item gates the order."""
        a, b = forecasts["FLT-405"], forecasts["CTL-330"]
        assert a["lead_time_days"] != b["lead_time_days"]
        response = client.post(
            "/api/restock-orders",
            json={"items": [_item(a), _item(b)], "budget": 100000},
        )
        assert response.status_code == 200
        expected = max(a["lead_time_days"], b["lead_time_days"])
        assert response.json()["lead_time_days"] == expected

    def test_empty_items_rejected(self, client):
        """Test that an order without items is rejected."""
        response = client.post("/api/restock-orders", json={"items": [], "budget": 1000})
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_over_budget_rejected(self, client, forecasts):
        """Test that an order costing more than the budget is rejected."""
        item = _item(forecasts["CTL-330"], 100)
        response = client.post("/api/restock-orders", json={"items": [item], "budget": 1})
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()

    def test_unknown_sku_rejected(self, client):
        """Test that an unknown SKU is rejected."""
        item = {"sku": "NOPE-999", "name": "Ghost", "quantity": 1, "unit_cost": 1.0}
        response = client.post("/api/restock-orders", json={"items": [item], "budget": 1000})
        assert response.status_code == 400
        assert "unknown sku" in response.json()["detail"].lower()

    def test_get_lists_new_order_first(self, client, forecasts):
        """Test that submitted orders are listed, newest first."""
        item = _item(forecasts["BRG-102"], 2)
        created = client.post("/api/restock-orders", json={"items": [item], "budget": 10000}).json()

        response = client.get("/api/restock-orders")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert data[0]["id"] == created["id"]
        assert data[0]["order_number"] == created["order_number"]
