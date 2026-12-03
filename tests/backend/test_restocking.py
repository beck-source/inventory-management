"""
Tests for restocking API endpoints.
"""
from datetime import datetime, timedelta

import pytest

import main


@pytest.fixture(autouse=True)
def clear_restock_orders():
    """Submitted orders are stored in module memory, so reset them around every test."""
    main.restock_orders.clear()
    yield
    main.restock_orders.clear()


def get_forecasts(client):
    return {f["item_sku"]: f for f in client.get("/api/demand").json()}


class TestRestockRecommendations:
    """Test suite for GET /api/restocking/recommendations."""

    def test_get_recommendations(self, client):
        """Test getting recommendations returns the expected structure."""
        response = client.get("/api/restocking/recommendations?budget=5000")
        assert response.status_code == 200

        data = response.json()
        for field in ["budget", "items", "total_cost", "remaining_budget", "full_restock_cost"]:
            assert field in data
        assert data["budget"] == 5000
        assert len(data["items"]) > 0

        item = data["items"][0]
        for field in ["item_sku", "item_name", "trend", "demand_gap", "quantity",
                      "unit_cost", "line_total", "lead_time_days"]:
            assert field in item

    def test_recommendations_stay_within_budget(self, client):
        """Test that the recommended total never exceeds the budget."""
        for budget in [0, 50, 1234.56, 5000, 9000, 50000]:
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget + 0.001
            assert abs(data["remaining_budget"] - (budget - data["total_cost"])) < 0.01

    def test_recommendation_totals_calculation(self, client):
        """Test that line totals and total cost match quantity times unit cost."""
        data = client.get("/api/restocking/recommendations?budget=8000").json()

        for item in data["items"]:
            assert abs(item["line_total"] - item["quantity"] * item["unit_cost"]) < 0.01
        assert abs(data["total_cost"] - sum(i["line_total"] for i in data["items"])) < 0.01

    def test_recommendations_use_server_prices(self, client):
        """Test that recommended prices and lead times match the demand forecast data."""
        forecasts = get_forecasts(client)
        data = client.get("/api/restocking/recommendations?budget=10000").json()

        for item in data["items"]:
            forecast = forecasts[item["item_sku"]]
            assert item["unit_cost"] == forecast["unit_cost"]
            assert item["lead_time_days"] == forecast["lead_time_days"]

    def test_recommendations_exclude_non_growing_items(self, client):
        """Test that items with flat or decreasing demand are never recommended."""
        forecasts = get_forecasts(client)
        data = client.get("/api/restocking/recommendations?budget=1000000").json()

        recommended = {i["item_sku"] for i in data["items"]}
        for sku, f in forecasts.items():
            if f["forecasted_demand"] <= f["current_demand"]:
                assert sku not in recommended

    def test_quantity_never_exceeds_demand_gap(self, client):
        """Test that each quantity is positive and at most the forecast demand gap."""
        forecasts = get_forecasts(client)
        data = client.get("/api/restocking/recommendations?budget=1000000").json()

        for item in data["items"]:
            f = forecasts[item["item_sku"]]
            assert item["demand_gap"] == f["forecasted_demand"] - f["current_demand"]
            assert 0 < item["quantity"] <= item["demand_gap"]

    def test_large_budget_fills_every_gap(self, client):
        """Test that a budget above the full restock cost fills every gap completely."""
        data = client.get("/api/restocking/recommendations?budget=1000000").json()

        for item in data["items"]:
            assert item["quantity"] == item["demand_gap"]
        assert abs(data["total_cost"] - data["full_restock_cost"]) < 0.01

    def test_highest_growth_item_ranked_first(self, client):
        """Test that the fastest-growing item by percentage is recommended first."""
        forecasts = get_forecasts(client)
        growing = [f for f in forecasts.values() if f["forecasted_demand"] > f["current_demand"]]
        top = max(growing, key=lambda f: (f["forecasted_demand"] - f["current_demand"]) / f["current_demand"])

        data = client.get("/api/restocking/recommendations?budget=1000000").json()
        assert data["items"][0]["item_sku"] == top["item_sku"]

    def test_zero_budget_returns_no_items(self, client):
        """Test that a zero budget recommends nothing."""
        data = client.get("/api/restocking/recommendations?budget=0").json()
        assert data["items"] == []
        assert data["total_cost"] == 0

    def test_recommendations_require_budget(self, client):
        """Test that budget is required and must be non-negative."""
        assert client.get("/api/restocking/recommendations").status_code == 422
        assert client.get("/api/restocking/recommendations?budget=-1").status_code == 422


class TestRestockOrders:
    """Test suite for POST and GET /api/restocking/orders."""

    def test_no_orders_initially(self, client):
        """Test that the submitted orders list starts empty."""
        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_restock_order(self, client):
        """Test submitting a recommended order creates it with server-side pricing."""
        rec = client.get("/api/restocking/recommendations?budget=5000").json()
        payload = {
            "budget": 5000,
            "items": [{"item_sku": i["item_sku"], "quantity": i["quantity"]} for i in rec["items"]],
        }

        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["status"] == "Submitted"
        assert order["order_number"].startswith("RST-")
        assert abs(order["total_cost"] - rec["total_cost"]) < 0.01
        assert len(order["items"]) == len(rec["items"])

    def test_order_lead_time_is_slowest_item(self, client):
        """Test that order lead time is the longest item lead time and sets expected delivery."""
        forecasts = get_forecasts(client)
        payload = {
            "budget": 1000,
            "items": [{"item_sku": "FLT-405", "quantity": 10}, {"item_sku": "VLV-506", "quantity": 1}],
        }

        order = client.post("/api/restocking/orders", json=payload).json()

        expected_lead = max(forecasts["FLT-405"]["lead_time_days"], forecasts["VLV-506"]["lead_time_days"])
        assert order["lead_time_days"] == expected_lead

        ordered = datetime.fromisoformat(order["order_date"])
        delivery = datetime.fromisoformat(order["expected_delivery"])
        assert delivery - ordered == timedelta(days=expected_lead)

    def test_submitted_order_appears_in_list(self, client):
        """Test that submitted orders are listed newest first."""
        first = client.post("/api/restocking/orders",
                            json={"budget": 100, "items": [{"item_sku": "FLT-405", "quantity": 1}]}).json()
        second = client.post("/api/restocking/orders",
                             json={"budget": 100, "items": [{"item_sku": "GSK-203", "quantity": 1}]}).json()

        orders = client.get("/api/restocking/orders").json()
        assert [o["id"] for o in orders] == [second["id"], first["id"]]

    def test_order_ignores_client_prices(self, client):
        """Test that the order total uses server prices even if the client sends extra fields."""
        forecasts = get_forecasts(client)
        payload = {"budget": 1000, "items": [{"item_sku": "WDG-001", "quantity": 2, "unit_cost": 0.01}]}

        order = client.post("/api/restocking/orders", json=payload).json()
        assert abs(order["total_cost"] - 2 * forecasts["WDG-001"]["unit_cost"]) < 0.01

    def test_order_over_budget_rejected(self, client):
        """Test that an order costing more than the budget is rejected and not stored."""
        payload = {"budget": 10, "items": [{"item_sku": "WDG-001", "quantity": 5}]}

        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()
        assert client.get("/api/restocking/orders").json() == []

    def test_order_unknown_sku_rejected(self, client):
        """Test that an unknown SKU is rejected."""
        payload = {"budget": 1000, "items": [{"item_sku": "NOPE-999", "quantity": 1}]}

        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 400
        assert "unknown sku" in response.json()["detail"].lower()

    def test_order_duplicate_sku_rejected(self, client):
        """Test that the same SKU twice in one order is rejected."""
        payload = {"budget": 1000, "items": [{"item_sku": "FLT-405", "quantity": 1},
                                             {"item_sku": "FLT-405", "quantity": 2}]}

        assert client.post("/api/restocking/orders", json=payload).status_code == 400

    def test_order_invalid_input_rejected(self, client):
        """Test that empty orders and non-positive quantities fail validation."""
        assert client.post("/api/restocking/orders",
                           json={"budget": 100, "items": []}).status_code == 422
        assert client.post("/api/restocking/orders",
                           json={"budget": 100, "items": [{"item_sku": "FLT-405", "quantity": 0}]}).status_code == 422
