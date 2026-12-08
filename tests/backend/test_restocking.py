"""
Tests for restocking API endpoints (recommendations and submitted orders).
"""
import pytest

import main


@pytest.fixture(autouse=True)
def clear_submitted_orders():
    """Submitted orders live in a module-level list, so isolate every test from the others."""
    main.submitted_orders.clear()
    yield
    main.submitted_orders.clear()


class TestRestockingRecommendations:
    """Test suite for GET /api/restocking/recommendations."""

    def test_zero_budget_recommends_nothing(self, client):
        """Test that a zero budget yields no items but still reports the slider maximum."""
        response = client.get("/api/restocking/recommendations?budget=0")
        assert response.status_code == 200

        data = response.json()
        assert data["items"] == []
        assert data["total_cost"] == 0
        assert data["full_restock_cost"] > 0

    def test_recommendations_never_exceed_budget(self, client):
        """Test that total cost stays within the budget for several budgets."""
        for budget in (50, 500, 5000, 20000):
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget
            assert data["total_cost"] + data["remaining_budget"] == pytest.approx(budget)

    def test_rising_demand_items_come_first(self, client):
        """Test that increasing-trend items are prioritised over stable ones."""
        data = client.get("/api/restocking/recommendations?budget=100000").json()
        trends = [item["trend"] for item in data["items"]]
        assert trends == sorted(trends, key={"increasing": 0, "stable": 1, "decreasing": 2}.get)

    def test_full_budget_covers_every_shortfall(self, client):
        """Test that a budget equal to full_restock_cost buys every missing unit."""
        full_cost = client.get("/api/restocking/recommendations?budget=0").json()["full_restock_cost"]
        data = client.get(f"/api/restocking/recommendations?budget={full_cost}").json()

        assert all(item["recommended_quantity"] == item["shortfall"] for item in data["items"])
        assert data["total_cost"] == pytest.approx(full_cost, abs=0.01)

    def test_item_without_shortfall_is_not_recommended(self, client):
        """Test that items whose stock already covers forecasted demand are excluded."""
        data = client.get("/api/restocking/recommendations?budget=100000").json()
        skus = [item["sku"] for item in data["items"]]
        assert "PSU-501" not in skus  # stock 420 vs forecast 252
        assert "MTR-304" not in skus  # decreasing demand, stock above forecast

    def test_negative_budget_rejected(self, client):
        """Test that a negative budget returns 400."""
        response = client.get("/api/restocking/recommendations?budget=-1")
        assert response.status_code == 400


class TestRestockingOrders:
    """Test suite for POST and GET /api/restocking/orders."""

    def test_create_order_uses_server_prices_and_max_lead_time(self, client):
        """Test that price comes from the catalog and lead time is the slowest item's."""
        payload = {"items": [
            {"sku": "WDG-001", "quantity": 10},  # lead time 14 days
            {"sku": "FLT-405", "quantity": 20},  # lead time 5 days
        ]}
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["status"] == "Submitted"
        assert order["lead_time_days"] == 14
        assert order["total_value"] == pytest.approx(10 * 42.50 + 20 * 6.25)
        assert order["expected_delivery"] > order["order_date"]

    def test_submitted_orders_listed_newest_first(self, client):
        """Test that submitted orders are returned most recent first."""
        client.post("/api/restocking/orders", json={"items": [{"sku": "WDG-001", "quantity": 1}]})
        client.post("/api/restocking/orders", json={"items": [{"sku": "FLT-405", "quantity": 1}]})

        orders = client.get("/api/restocking/orders").json()
        assert [o["items"][0]["sku"] for o in orders] == ["FLT-405", "WDG-001"]

    def test_empty_order_rejected(self, client):
        """Test that an order without items returns 400."""
        response = client.post("/api/restocking/orders", json={"items": []})
        assert response.status_code == 400

    def test_unknown_sku_rejected(self, client):
        """Test that an unknown SKU returns 400 and nothing is stored."""
        response = client.post("/api/restocking/orders", json={"items": [{"sku": "NOPE-000", "quantity": 1}]})
        assert response.status_code == 400
        assert client.get("/api/restocking/orders").json() == []

    def test_non_positive_quantity_rejected(self, client):
        """Test that a zero quantity returns 400."""
        response = client.post("/api/restocking/orders", json={"items": [{"sku": "WDG-001", "quantity": 0}]})
        assert response.status_code == 400
