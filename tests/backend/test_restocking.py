"""
Tests for restocking API endpoints.
"""
import pytest


def _forecast_by_sku(client):
    return {f["item_sku"]: f for f in client.get("/api/demand").json()}


class TestRestockingOrderEndpoints:
    """Test suite for restocking order endpoints."""

    def test_demand_forecasts_include_restocking_fields(self, client):
        """Demand forecasts carry the cost, stock and lead time used for restocking."""
        data = client.get("/api/demand").json()
        assert len(data) > 0

        for forecast in data:
            assert isinstance(forecast["unit_cost"], (int, float))
            assert isinstance(forecast["quantity_on_hand"], int)
            assert isinstance(forecast["lead_time_days"], int)
            assert forecast["unit_cost"] > 0
            assert forecast["quantity_on_hand"] >= 0
            assert forecast["lead_time_days"] > 0

    def test_get_restocking_orders_initially_empty(self, client):
        """No restocking orders exist before any are submitted."""
        response = client.get("/api/restocking-orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_restocking_order(self, client):
        """A valid order is accepted with server-computed totals and lead time."""
        forecasts = _forecast_by_sku(client)
        a, b = forecasts["WDG-001"], forecasts["CTL-330"]
        payload = {
            "budget": 10000,
            "items": [
                {"sku": a["item_sku"], "quantity": 10},
                {"sku": b["item_sku"], "quantity": 5},
            ],
        }

        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 200

        order = response.json()
        expected_total = 10 * a["unit_cost"] + 5 * b["unit_cost"]
        assert abs(order["total_value"] - expected_total) < 0.01
        assert order["budget"] == 10000
        assert order["status"] == "Submitted"
        assert order["order_number"].startswith("RST-")
        assert len(order["items"]) == 2
        # The order ships together, so the slowest item sets the lead time
        assert order["lead_time_days"] == max(a["lead_time_days"], b["lead_time_days"])
        assert "T" in order["expected_delivery"]
        assert "T" in order["submitted_at"]

    def test_created_order_is_listed(self, client):
        """A submitted order shows up in the list endpoint."""
        payload = {"budget": 1000, "items": [{"sku": "FLT-405", "quantity": 10}]}
        created = client.post("/api/restocking-orders", json=payload).json()

        listed = client.get("/api/restocking-orders").json()
        assert len(listed) == 1
        assert listed[0]["id"] == created["id"]
        assert listed[0]["order_number"] == created["order_number"]

    def test_restocking_orders_newest_first(self, client):
        """The list endpoint returns the most recent order first."""
        first = client.post(
            "/api/restocking-orders",
            json={"budget": 1000, "items": [{"sku": "FLT-405", "quantity": 1}]},
        ).json()
        second = client.post(
            "/api/restocking-orders",
            json={"budget": 1000, "items": [{"sku": "FLT-405", "quantity": 2}]},
        ).json()

        listed = client.get("/api/restocking-orders").json()
        assert [o["id"] for o in listed] == [second["id"], first["id"]]
        assert first["order_number"] != second["order_number"]

    def test_server_ignores_client_supplied_prices(self, client):
        """Unit cost always comes from server data, even if the client sends its own."""
        forecast = _forecast_by_sku(client)["FLT-405"]
        payload = {
            "budget": 1000,
            "items": [{"sku": "FLT-405", "quantity": 10, "unit_cost": 0.01}],
        }

        order = client.post("/api/restocking-orders", json=payload).json()
        assert order["items"][0]["unit_cost"] == forecast["unit_cost"]
        assert abs(order["total_value"] - 10 * forecast["unit_cost"]) < 0.01

    def test_order_at_exact_budget_is_accepted(self, client):
        """A total equal to the budget is allowed."""
        forecast = _forecast_by_sku(client)["FLT-405"]
        payload = {"budget": 10 * forecast["unit_cost"], "items": [{"sku": "FLT-405", "quantity": 10}]}
        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 200

    def test_reject_total_over_budget(self, client):
        """An order costing more than the budget is rejected and not stored."""
        payload = {"budget": 1, "items": [{"sku": "FLT-405", "quantity": 100}]}
        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()
        assert client.get("/api/restocking-orders").json() == []

    def test_reject_unknown_sku(self, client):
        """An unknown SKU is rejected."""
        payload = {"budget": 1000, "items": [{"sku": "NOPE-000", "quantity": 1}]}
        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 400
        assert "unknown sku" in response.json()["detail"].lower()

    @pytest.mark.parametrize("quantity", [0, -5])
    def test_reject_non_positive_quantity(self, client, quantity):
        """Zero or negative quantities are rejected."""
        payload = {"budget": 1000, "items": [{"sku": "FLT-405", "quantity": quantity}]}
        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 400

    def test_reject_empty_items(self, client):
        """An order with no items is rejected."""
        response = client.post("/api/restocking-orders", json={"budget": 1000, "items": []})
        assert response.status_code == 400

    def test_reject_duplicate_sku(self, client):
        """The same SKU may not appear twice in one order."""
        payload = {
            "budget": 1000,
            "items": [{"sku": "FLT-405", "quantity": 1}, {"sku": "FLT-405", "quantity": 2}],
        }
        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 400

    def test_reject_negative_budget(self, client):
        """A negative budget fails request validation."""
        payload = {"budget": -1, "items": [{"sku": "FLT-405", "quantity": 1}]}
        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 422
