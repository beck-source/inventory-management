"""
Tests for restocking API endpoints.
"""
import pytest


class TestRestockingEndpoints:
    """Test suite for restocking-related endpoints."""

    def test_demand_forecasts_include_restocking_fields(self, client):
        """Forecasts must carry the cost, category and stock used to size orders."""
        response = client.get("/api/demand")
        assert response.status_code == 200

        for forecast in response.json():
            assert isinstance(forecast["unit_cost"], (int, float))
            assert forecast["unit_cost"] > 0
            assert isinstance(forecast["current_stock"], int)
            assert forecast["current_stock"] >= 0
            assert forecast["category"] != "Unknown"

    def test_create_restocking_order(self, client):
        """Test submitting a restocking order."""
        forecast = client.get("/api/demand").json()[0]
        response = client.post(
            "/api/restocking/orders",
            json={"items": [{"sku": forecast["item_sku"], "quantity": 10}]},
        )
        assert response.status_code == 201

        order = response.json()
        assert order["order_number"].startswith("RST-")
        assert order["status"] == "Submitted"
        assert len(order["items"]) == 1
        assert order["items"][0]["sku"] == forecast["item_sku"]
        assert order["lead_time_days"] > 0
        assert "T" in order["expected_delivery"]

    def test_restocking_order_total_calculation(self, client):
        """Prices come from the server's forecast data, not from the client."""
        forecasts = client.get("/api/demand").json()[:2]
        items = [{"sku": f["item_sku"], "quantity": 3} for f in forecasts]
        order = client.post("/api/restocking/orders", json={"items": items}).json()

        expected = sum(3 * f["unit_cost"] for f in forecasts)
        assert abs(order["total_value"] - expected) < 0.01

    def test_restocking_lead_time_is_longest_item(self, client):
        """An order ships complete, so its lead time is the longest of its items."""
        forecasts = client.get("/api/demand").json()
        items = [{"sku": f["item_sku"], "quantity": 1} for f in forecasts]
        order = client.post("/api/restocking/orders", json={"items": items}).json()

        assert order["lead_time_days"] == max(l["lead_time_days"] for l in order["items"])

    def test_get_restocking_orders_lists_submitted_order(self, client):
        """A submitted order appears in the list, newest first."""
        sku = client.get("/api/demand").json()[0]["item_sku"]
        created = client.post(
            "/api/restocking/orders", json={"items": [{"sku": sku, "quantity": 5}]}
        ).json()

        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert data[0]["id"] == created["id"]

    def test_create_restocking_order_empty(self, client):
        """Test submitting an order with no items."""
        response = client.post("/api/restocking/orders", json={"items": []})
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_create_restocking_order_unknown_sku(self, client):
        """Test submitting an order with an unknown SKU."""
        response = client.post(
            "/api/restocking/orders",
            json={"items": [{"sku": "NOPE-999", "quantity": 1}]},
        )
        assert response.status_code == 400
        assert "unknown sku" in response.json()["detail"].lower()

    def test_create_restocking_order_invalid_quantity(self, client):
        """Test submitting an order with a non-positive quantity."""
        sku = client.get("/api/demand").json()[0]["item_sku"]
        response = client.post(
            "/api/restocking/orders",
            json={"items": [{"sku": sku, "quantity": 0}]},
        )
        assert response.status_code == 400
