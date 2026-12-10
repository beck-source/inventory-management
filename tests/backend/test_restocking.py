"""
Tests for restocking API endpoints.
"""
import itertools
from datetime import datetime, timedelta

import pytest

import main


@pytest.fixture(autouse=True)
def reset_restock_orders():
    """Restock orders and their number counter live in module memory, so reset them around each test."""
    main.restock_orders.clear()
    main.restock_order_numbers = itertools.count(1)
    yield
    main.restock_orders.clear()
    main.restock_order_numbers = itertools.count(1)


@pytest.fixture
def forecasts(client):
    """Demand forecasts keyed by SKU."""
    response = client.get("/api/demand")
    return {f["item_sku"]: f for f in response.json()}


class TestRestockRecommendations:
    """Test suite for GET /api/restock/recommendations."""

    def test_get_recommendations_structure(self, client):
        """Test the response structure for a typical budget."""
        response = client.get("/api/restock/recommendations?budget=2000")
        assert response.status_code == 200

        data = response.json()
        for field in ["budget", "items", "total_cost", "remaining_budget", "full_restock_cost"]:
            assert field in data
        assert len(data["items"]) > 0

        for item in data["items"]:
            for field in ["sku", "name", "trend", "shortfall", "unit_cost",
                          "lead_time_days", "recommended_qty", "line_total"]:
                assert field in item
            assert isinstance(item["recommended_qty"], int)
            assert item["recommended_qty"] >= 1
            assert item["recommended_qty"] <= item["shortfall"]
            assert abs(item["line_total"] - item["recommended_qty"] * item["unit_cost"]) < 0.01

    @pytest.mark.parametrize("budget", [50, 500, 1234.56, 2000, 3000])
    def test_recommendations_total_within_budget(self, client, budget):
        """Test that the total cost never exceeds the budget."""
        data = client.get(f"/api/restock/recommendations?budget={budget}").json()

        assert data["total_cost"] <= budget + 0.01
        assert abs(sum(i["line_total"] for i in data["items"]) - data["total_cost"]) < 0.01
        assert abs(data["budget"] - data["total_cost"] - data["remaining_budget"]) < 0.01

    def test_recommendations_zero_budget(self, client):
        """Test that a zero budget recommends nothing."""
        data = client.get("/api/restock/recommendations?budget=0").json()

        assert data["items"] == []
        assert data["total_cost"] == 0

    def test_recommendations_negative_budget(self, client):
        """Test that a negative budget is rejected."""
        response = client.get("/api/restock/recommendations?budget=-100")
        assert response.status_code == 422

    @pytest.mark.parametrize("budget", ["inf", "nan"])
    def test_recommendations_non_finite_budget(self, client, budget):
        """Test that infinite or NaN budgets are rejected instead of crashing."""
        response = client.get(f"/api/restock/recommendations?budget={budget}")
        assert response.status_code == 422

    def test_recommendations_missing_budget(self, client):
        """Test that the budget parameter is required."""
        response = client.get("/api/restock/recommendations")
        assert response.status_code == 422

    def test_recommendations_skip_items_without_shortfall(self, client, forecasts):
        """Test that items with no shortfall (e.g. decreasing demand) are never recommended."""
        data = client.get("/api/restock/recommendations?budget=1000000").json()
        recommended = {i["sku"] for i in data["items"]}

        for sku, f in forecasts.items():
            if f["forecasted_demand"] <= f["current_demand"]:
                assert sku not in recommended

    def test_recommendations_large_budget_covers_full_shortfall(self, client, forecasts):
        """Test that an ample budget fully covers every eligible item."""
        data = client.get("/api/restock/recommendations?budget=1000000").json()

        eligible = [f for f in forecasts.values() if f["forecasted_demand"] > f["current_demand"]]
        assert len(data["items"]) == len(eligible)
        for item in data["items"]:
            assert item["recommended_qty"] == item["shortfall"]
        assert abs(data["total_cost"] - data["full_restock_cost"]) < 0.01

    def test_recommendations_increasing_trend_first(self, client):
        """Test that increasing-trend items are ranked ahead of others."""
        data = client.get("/api/restock/recommendations?budget=1000000").json()
        trend_rank = {"increasing": 0, "stable": 1, "decreasing": 2}

        ranks = [trend_rank[i["trend"]] for i in data["items"]]
        assert ranks == sorted(ranks)
        assert data["items"][0]["trend"] == "increasing"

    def test_recommendations_small_budget_goes_to_top_priority(self, client):
        """Test that a small budget is spent on the highest-priority item first."""
        full = client.get("/api/restock/recommendations?budget=1000000").json()
        top = full["items"][0]

        data = client.get("/api/restock/recommendations?budget=100").json()
        assert data["items"][0]["sku"] == top["sku"]
        assert data["items"][0]["recommended_qty"] < top["shortfall"]


class TestRestockOrders:
    """Test suite for /api/restock-orders."""

    def test_create_restock_order(self, client, forecasts):
        """Test submitting a valid restocking order."""
        payload = {
            "budget": 500,
            "items": [
                {"sku": "GSK-203", "quantity": 10},
                {"sku": "CTL-330", "quantity": 1},
            ],
        }
        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["order_number"] == "RST-0001"
        assert order["status"] == "Submitted"
        assert len(order["items"]) == 2

        expected_total = (10 * forecasts["GSK-203"]["unit_cost"]
                          + 1 * forecasts["CTL-330"]["unit_cost"])
        assert abs(order["total_cost"] - expected_total) < 0.01

    def test_restock_order_lead_time_is_slowest_item(self, client, forecasts):
        """Test that order lead time equals its slowest item and sets expected delivery."""
        payload = {
            "budget": 1000,
            "items": [
                {"sku": "GSK-203", "quantity": 5},
                {"sku": "CTL-330", "quantity": 1},
            ],
        }
        order = client.post("/api/restock-orders", json=payload).json()

        expected_days = max(forecasts["GSK-203"]["lead_time_days"],
                            forecasts["CTL-330"]["lead_time_days"])
        assert order["lead_time_days"] == expected_days

        submitted = datetime.fromisoformat(order["submitted_date"])
        delivery = datetime.fromisoformat(order["expected_delivery"])
        assert delivery - submitted == timedelta(days=expected_days)

    def test_restock_order_uses_server_prices(self, client, forecasts):
        """Test that unit costs come from server data, not the request."""
        payload = {
            "budget": 1000,
            "items": [{"sku": "WDG-001", "quantity": 2, "unit_cost": 0.01}],
        }
        order = client.post("/api/restock-orders", json=payload).json()

        assert order["items"][0]["unit_cost"] == forecasts["WDG-001"]["unit_cost"]

    def test_restock_order_unknown_sku(self, client):
        """Test that an unknown SKU is rejected."""
        payload = {"budget": 1000, "items": [{"sku": "NOPE-999", "quantity": 1}]}
        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 400
        assert "unknown sku" in response.json()["detail"].lower()

    def test_restock_order_non_positive_quantity(self, client):
        """Test that zero or negative quantities are rejected."""
        payload = {"budget": 1000, "items": [{"sku": "GSK-203", "quantity": 0}]}
        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 400

    def test_restock_order_duplicate_sku(self, client):
        """Test that the same SKU cannot appear twice in one order."""
        payload = {
            "budget": 1000,
            "items": [{"sku": "GSK-203", "quantity": 1}, {"sku": "GSK-203", "quantity": 2}],
        }
        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 400
        assert "duplicate" in response.json()["detail"].lower()

    def test_restock_order_negative_budget(self, client):
        """Test that a negative budget is rejected by validation."""
        payload = {"budget": -5, "items": [{"sku": "GSK-203", "quantity": 1}]}
        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 422

    def test_restock_order_empty_items(self, client):
        """Test that an order with no items is rejected."""
        response = client.post("/api/restock-orders", json={"budget": 1000, "items": []})
        assert response.status_code == 400

    def test_restock_order_over_budget(self, client):
        """Test that an order costing more than the budget is rejected."""
        payload = {"budget": 100, "items": [{"sku": "MTR-304", "quantity": 1}]}
        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()

    def test_get_restock_orders_empty(self, client):
        """Test listing restock orders when none have been placed."""
        response = client.get("/api/restock-orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_get_restock_orders_newest_first(self, client):
        """Test that submitted orders are listed newest first."""
        for qty in (1, 2):
            client.post("/api/restock-orders",
                        json={"budget": 1000, "items": [{"sku": "GSK-203", "quantity": qty}]})

        data = client.get("/api/restock-orders").json()
        assert [o["order_number"] for o in data] == ["RST-0002", "RST-0001"]

    def test_recommendations_can_be_ordered(self, client):
        """Test that the recommended items for a budget can be submitted as-is."""
        rec = client.get("/api/restock/recommendations?budget=2000").json()
        payload = {
            "budget": 2000,
            "items": [{"sku": i["sku"], "quantity": i["recommended_qty"]} for i in rec["items"]],
        }
        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 201
        assert abs(response.json()["total_cost"] - rec["total_cost"]) < 0.01
