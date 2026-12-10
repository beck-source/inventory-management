"""
Tests for restocking API endpoints.
"""
from datetime import datetime, timedelta

import pytest

import main
from main import compute_lead_time


@pytest.fixture(autouse=True)
def clear_restocking_orders():
    """Submitted orders live in a module-level list, so reset it around every test."""
    main.restocking_orders.clear()
    yield
    main.restocking_orders.clear()


class TestRestockingRecommendations:
    """Test suite for GET /api/restocking/recommendations."""

    def test_get_recommendations_structure(self, client):
        """Test the recommendation response structure and types."""
        response = client.get("/api/restocking/recommendations?budget=5000")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, dict)
        for field in ("budget", "items", "total_cost", "remaining_budget"):
            assert field in data
        assert isinstance(data["items"], list)

        for line in data["items"]:
            assert isinstance(line["sku"], str)
            assert isinstance(line["name"], str)
            assert isinstance(line["quantity"], int)
            assert isinstance(line["unit_cost"], (int, float))
            assert line["quantity"] > 0
            assert abs(line["line_total"] - line["quantity"] * line["unit_cost"]) < 0.01

    def test_zero_budget_returns_no_items(self, client):
        """Test that a zero budget recommends nothing."""
        response = client.get("/api/restocking/recommendations?budget=0")
        assert response.status_code == 200

        data = response.json()
        assert data["items"] == []
        assert data["total_cost"] == 0
        assert data["remaining_budget"] == 0

    def test_full_budget_recommends_all_increasing_items(self, client):
        """Test that a large budget covers the full increase of every rising item."""
        response = client.get("/api/restocking/recommendations?budget=10000")
        data = response.json()

        forecasts = client.get("/api/demand").json()
        increasing = {f["item_sku"]: f for f in forecasts if f["trend"] == "increasing"}

        assert {line["sku"] for line in data["items"]} == set(increasing)
        for line in data["items"]:
            forecast = increasing[line["sku"]]
            assert line["quantity"] == forecast["forecasted_demand"] - forecast["current_demand"]
        assert abs(data["total_cost"] - 9485.0) < 0.01
        assert abs(data["remaining_budget"] - 515.0) < 0.01

    def test_recommendations_only_include_increasing_trend(self, client):
        """Test that stable and decreasing items are never recommended."""
        forecasts = client.get("/api/demand").json()
        increasing_skus = {f["item_sku"] for f in forecasts if f["trend"] == "increasing"}

        data = client.get("/api/restocking/recommendations?budget=100000").json()
        for line in data["items"]:
            assert line["sku"] in increasing_skus

    def test_recommendations_sorted_by_growth_percent(self, client):
        """Test that items are ordered by forecasted growth percentage, highest first."""
        forecasts = {f["item_sku"]: f for f in client.get("/api/demand").json()}
        data = client.get("/api/restocking/recommendations?budget=10000").json()

        growth = [
            (forecasts[l["sku"]]["forecasted_demand"] - forecasts[l["sku"]]["current_demand"])
            / forecasts[l["sku"]]["current_demand"]
            for l in data["items"]
        ]
        assert growth == sorted(growth, reverse=True)

    def test_partial_budget_stays_within_budget(self, client):
        """Test that a small budget gets a partial line and never exceeds the budget."""
        data = client.get("/api/restocking/recommendations?budget=1000").json()

        assert data["total_cost"] <= 1000
        assert abs(data["total_cost"] + data["remaining_budget"] - 1000) < 0.01
        # Top-growth item (WDG-001 at $45) only partially fits: 22 units = $990
        assert data["items"][0]["sku"] == "WDG-001"
        assert data["items"][0]["quantity"] == 22

    def test_total_cost_never_exceeds_budget(self, client):
        """Test the budget constraint across a range of budgets."""
        for budget in (0, 8, 100, 2500, 6750, 7625, 9484, 9485, 20000):
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget + 0.001
            assert data["remaining_budget"] >= -0.001

    def test_negative_budget_rejected(self, client):
        """Test that a negative budget returns 400."""
        response = client.get("/api/restocking/recommendations?budget=-1")
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_non_numeric_budget_rejected(self, client):
        """Test that a non-numeric budget fails validation."""
        response = client.get("/api/restocking/recommendations?budget=abc")
        assert response.status_code == 422


class TestRestockingOrders:
    """Test suite for /api/restocking-orders."""

    def test_get_restocking_orders_empty(self, client):
        """Test that no orders are listed before any is submitted."""
        response = client.get("/api/restocking-orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_restocking_order(self, client):
        """Test submitting a restocking order."""
        recommendation = client.get("/api/restocking/recommendations?budget=5000").json()

        response = client.post("/api/restocking-orders", json={"budget": 5000})
        assert response.status_code == 201

        order = response.json()
        assert order["id"] == "RST-0001"
        assert order["order_number"].startswith("RST-")
        assert order["status"] == "Submitted"
        assert order["budget"] == 5000
        assert order["items"] == recommendation["items"]
        assert order["total_cost"] == recommendation["total_cost"]

    def test_restocking_order_lead_time(self, client):
        """Test that lead time and expected delivery are consistent."""
        order = client.post("/api/restocking-orders", json={"budget": 10000}).json()

        total_quantity = sum(line["quantity"] for line in order["items"])
        assert order["lead_time_days"] == compute_lead_time(total_quantity)

        created = datetime.fromisoformat(order["created_date"])
        expected = datetime.fromisoformat(order["expected_delivery"])
        assert expected - created == timedelta(days=order["lead_time_days"])

    def test_create_order_with_insufficient_budget(self, client):
        """Test that a budget too small to buy anything is rejected."""
        response = client.post("/api/restocking-orders", json={"budget": 1})
        assert response.status_code == 400
        assert "detail" in response.json()
        assert client.get("/api/restocking-orders").json() == []

    def test_create_order_with_negative_budget(self, client):
        """Test that a negative budget is rejected."""
        response = client.post("/api/restocking-orders", json={"budget": -100})
        assert response.status_code == 400

    def test_create_order_missing_budget(self, client):
        """Test that the budget field is required."""
        response = client.post("/api/restocking-orders", json={})
        assert response.status_code == 422

    def test_submitted_orders_listed_most_recent_first(self, client):
        """Test that submitted orders appear in the list, newest first."""
        client.post("/api/restocking-orders", json={"budget": 1000})
        client.post("/api/restocking-orders", json={"budget": 5000})

        data = client.get("/api/restocking-orders").json()
        assert [o["id"] for o in data] == ["RST-0002", "RST-0001"]

    def test_restocking_orders_do_not_change_customer_orders(self, client):
        """Test that restocking orders stay separate from /api/orders."""
        before = len(client.get("/api/orders").json())
        client.post("/api/restocking-orders", json={"budget": 5000})
        assert len(client.get("/api/orders").json()) == before


class TestLeadTime:
    """Test suite for the lead time rule."""

    @pytest.mark.parametrize("quantity,days", [(0, 7), (499, 7), (500, 8), (1999, 10), (11500, 30), (100000, 30)])
    def test_compute_lead_time(self, quantity, days):
        """Test 7 days base + 1 day per 500 units, capped at 30."""
        assert compute_lead_time(quantity) == days
