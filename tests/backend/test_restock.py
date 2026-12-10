"""
Tests for restock order API endpoints.
"""
from datetime import datetime, timedelta

import pytest

import mock_data


@pytest.fixture(autouse=True)
def clear_restock_orders():
    """Restock orders live in a module-level list; reset it so tests stay independent."""
    mock_data.restock_orders.clear()
    yield
    mock_data.restock_orders.clear()


def _forecast(client, sku):
    return next(f for f in client.get("/api/demand").json() if f["item_sku"] == sku)


class TestDemandCostFields:
    """Demand forecasts must expose the cost and lead time used by restocking."""

    def test_demand_has_cost_and_lead_time(self, client):
        data = client.get("/api/demand").json()
        assert len(data) > 0

        for item in data:
            assert isinstance(item["unit_cost"], (int, float))
            assert item["unit_cost"] > 0
            assert isinstance(item["supplier_name"], str)
            assert isinstance(item["lead_time_days"], int)
            assert item["lead_time_days"] > 0


class TestCreateRestockOrder:
    """Test suite for POST /api/restock-orders."""

    def test_create_restock_order(self, client):
        wdg = _forecast(client, "WDG-001")
        response = client.post(
            "/api/restock-orders",
            json={"budget": 5000, "items": [{"item_sku": "WDG-001", "quantity": 100}]},
        )
        assert response.status_code == 201

        order = response.json()
        assert order["status"] == "Submitted"
        assert order["order_number"].startswith("RST-")
        assert abs(order["total_cost"] - 100 * wdg["unit_cost"]) < 0.01
        assert order["lead_time_days"] == wdg["lead_time_days"]
        assert order["budget"] == 5000
        assert len(order["items"]) == 1
        assert order["items"][0]["item_sku"] == "WDG-001"

    def test_lead_time_is_max_across_lines(self, client):
        fast = _forecast(client, "SNR-420")
        slow = _forecast(client, "CTL-330")
        response = client.post(
            "/api/restock-orders",
            json={
                "budget": 100000,
                "items": [
                    {"item_sku": "SNR-420", "quantity": 5},
                    {"item_sku": "CTL-330", "quantity": 5},
                ],
            },
        )
        assert response.status_code == 201

        order = response.json()
        assert fast["lead_time_days"] < slow["lead_time_days"]
        assert order["lead_time_days"] == slow["lead_time_days"]

        created = datetime.fromisoformat(order["created_date"])
        expected = datetime.fromisoformat(order["expected_delivery_date"])
        assert expected - created == timedelta(days=slow["lead_time_days"])

    def test_cost_is_computed_server_side(self, client):
        """A client-supplied price must be ignored."""
        wdg = _forecast(client, "WDG-001")
        response = client.post(
            "/api/restock-orders",
            json={
                "budget": 5000,
                "items": [{"item_sku": "WDG-001", "quantity": 10, "unit_cost": 0.01}],
            },
        )
        assert response.status_code == 201
        assert abs(response.json()["total_cost"] - 10 * wdg["unit_cost"]) < 0.01

    def test_over_budget_rejected(self, client):
        response = client.post(
            "/api/restock-orders",
            json={"budget": 10, "items": [{"item_sku": "WDG-001", "quantity": 100}]},
        )
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()

    def test_empty_items_rejected(self, client):
        response = client.post("/api/restock-orders", json={"budget": 1000, "items": []})
        assert response.status_code == 400

    def test_unknown_sku_rejected(self, client):
        response = client.post(
            "/api/restock-orders",
            json={"budget": 1000, "items": [{"item_sku": "NOPE-999", "quantity": 1}]},
        )
        assert response.status_code == 400
        assert "unknown sku" in response.json()["detail"].lower()

    @pytest.mark.parametrize("quantity", [0, -5])
    def test_non_positive_quantity_rejected(self, client, quantity):
        response = client.post(
            "/api/restock-orders",
            json={"budget": 1000, "items": [{"item_sku": "WDG-001", "quantity": quantity}]},
        )
        assert response.status_code == 400

    def test_missing_budget_is_validation_error(self, client):
        response = client.post(
            "/api/restock-orders",
            json={"items": [{"item_sku": "WDG-001", "quantity": 1}]},
        )
        assert response.status_code == 422


class TestGetRestockOrders:
    """Test suite for GET /api/restock-orders."""

    def test_get_empty_list(self, client):
        response = client.get("/api/restock-orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_orders_listed_newest_first(self, client):
        for sku in ["WDG-001", "GSK-203"]:
            client.post(
                "/api/restock-orders",
                json={"budget": 5000, "items": [{"item_sku": sku, "quantity": 1}]},
            )

        data = client.get("/api/restock-orders").json()
        assert len(data) == 2
        assert data[0]["items"][0]["item_sku"] == "GSK-203"
        assert data[1]["items"][0]["item_sku"] == "WDG-001"
        assert data[0]["order_number"] != data[1]["order_number"]
