"""
Tests for restocking API endpoints.
"""
import pytest

import mock_data


@pytest.fixture(autouse=True)
def clear_submitted_orders():
    """Keep tests isolated: submitted orders live in shared in-memory state."""
    mock_data.submitted_orders.clear()
    yield
    mock_data.submitted_orders.clear()


def get_forecast(client, sku):
    forecasts = client.get("/api/demand").json()
    return next(f for f in forecasts if f["item_sku"] == sku)


class TestRestockingEndpoints:
    """Test suite for restocking order endpoints."""

    def test_demand_forecasts_have_cost_and_lead_time(self, client):
        """Test that every forecast carries unit cost and lead time."""
        response = client.get("/api/demand")
        assert response.status_code == 200

        for forecast in response.json():
            assert isinstance(forecast["unit_cost"], (int, float))
            assert forecast["unit_cost"] > 0
            assert isinstance(forecast["lead_time_days"], int)
            assert forecast["lead_time_days"] > 0

    def test_get_restocking_orders_empty(self, client):
        """Test that no orders are returned before any are submitted."""
        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_restocking_order(self, client):
        """Test submitting a single-line restocking order."""
        forecast = get_forecast(client, "WDG-001")

        response = client.post(
            "/api/restocking/orders",
            json={"items": [{"item_sku": "WDG-001", "quantity": 10}]},
        )
        assert response.status_code == 201

        order = response.json()
        assert order["order_number"] == "RS-0001"
        assert order["status"] == "Submitted"
        assert order["lead_time_days"] == forecast["lead_time_days"]
        assert abs(order["total_cost"] - 10 * forecast["unit_cost"]) < 0.01

        line = order["items"][0]
        assert line["sku"] == "WDG-001"
        assert line["quantity"] == 10
        assert abs(line["line_total"] - 10 * forecast["unit_cost"]) < 0.01

    def test_order_lead_time_is_longest_line(self, client):
        """Test that order lead time is the maximum across its lines."""
        fast = get_forecast(client, "FLT-405")
        slow = get_forecast(client, "WDG-001")
        assert fast["lead_time_days"] < slow["lead_time_days"]

        response = client.post(
            "/api/restocking/orders",
            json={"items": [
                {"item_sku": "FLT-405", "quantity": 5},
                {"item_sku": "WDG-001", "quantity": 5},
            ]},
        )
        assert response.status_code == 201
        order = response.json()
        assert order["lead_time_days"] == slow["lead_time_days"]
        expected_total = 5 * fast["unit_cost"] + 5 * slow["unit_cost"]
        assert abs(order["total_cost"] - expected_total) < 0.01

    def test_expected_delivery_matches_lead_time(self, client):
        """Test that expected delivery is submitted date plus lead time."""
        from datetime import datetime

        response = client.post(
            "/api/restocking/orders",
            json={"items": [{"item_sku": "GSK-203", "quantity": 1}]},
        )
        order = response.json()

        submitted = datetime.fromisoformat(order["submitted_date"])
        expected = datetime.fromisoformat(order["expected_delivery"])
        assert (expected - submitted).days == order["lead_time_days"]

    def test_server_ignores_client_supplied_prices(self, client):
        """Test that prices come from the forecast, not the request body."""
        forecast = get_forecast(client, "GSK-203")

        response = client.post(
            "/api/restocking/orders",
            json={"items": [{
                "item_sku": "GSK-203",
                "quantity": 4,
                "unit_cost": 0.01,
                "lead_time_days": 1,
            }]},
        )
        assert response.status_code == 201
        order = response.json()
        assert abs(order["total_cost"] - 4 * forecast["unit_cost"]) < 0.01
        assert order["lead_time_days"] == forecast["lead_time_days"]

    def test_create_order_empty_items(self, client):
        """Test that an empty order is rejected."""
        response = client.post("/api/restocking/orders", json={"items": []})
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_create_order_unknown_sku(self, client):
        """Test that an unknown SKU is rejected."""
        response = client.post(
            "/api/restocking/orders",
            json={"items": [{"item_sku": "NOPE-999", "quantity": 1}]},
        )
        assert response.status_code == 400
        assert "unknown" in response.json()["detail"].lower()

    @pytest.mark.parametrize("quantity", [0, -5])
    def test_create_order_invalid_quantity(self, client, quantity):
        """Test that zero or negative quantities are rejected."""
        response = client.post(
            "/api/restocking/orders",
            json={"items": [{"item_sku": "WDG-001", "quantity": quantity}]},
        )
        assert response.status_code == 400

    def test_create_order_duplicate_sku(self, client):
        """Test that the same SKU twice in one order is rejected."""
        response = client.post(
            "/api/restocking/orders",
            json={"items": [
                {"item_sku": "WDG-001", "quantity": 1},
                {"item_sku": "WDG-001", "quantity": 2},
            ]},
        )
        assert response.status_code == 400

    def test_create_order_malformed_body(self, client):
        """Test that a malformed body returns a validation error."""
        response = client.post("/api/restocking/orders", json={"items": [{"item_sku": "WDG-001"}]})
        assert response.status_code == 422

    def test_rejected_order_is_not_stored(self, client):
        """Test that a failed submission leaves no order behind."""
        client.post("/api/restocking/orders", json={"items": []})
        assert client.get("/api/restocking/orders").json() == []

    def test_get_restocking_orders_newest_first(self, client):
        """Test that submitted orders are listed newest first."""
        client.post("/api/restocking/orders", json={"items": [{"item_sku": "WDG-001", "quantity": 1}]})
        client.post("/api/restocking/orders", json={"items": [{"item_sku": "FLT-405", "quantity": 1}]})

        response = client.get("/api/restocking/orders")
        assert response.status_code == 200

        data = response.json()
        assert [o["order_number"] for o in data] == ["RS-0002", "RS-0001"]

    def test_submitted_orders_do_not_affect_existing_orders(self, client):
        """Test that restocking orders stay out of /api/orders and the dashboard."""
        orders_before = client.get("/api/orders").json()
        summary_before = client.get("/api/dashboard/summary").json()

        client.post("/api/restocking/orders", json={"items": [{"item_sku": "WDG-001", "quantity": 100}]})

        assert client.get("/api/orders").json() == orders_before
        assert client.get("/api/dashboard/summary").json() == summary_before
