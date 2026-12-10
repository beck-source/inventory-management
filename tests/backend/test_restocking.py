"""
Tests for restocking API endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def clear_restocking_orders():
    """Submitted orders live in module-level memory; isolate each test."""
    main.restocking_orders.clear()
    yield
    main.restocking_orders.clear()


class TestRestockingRecommendations:
    """Test suite for restocking recommendation endpoint."""

    def test_zero_budget_recommends_nothing(self, client):
        """Test that a zero budget yields no recommendations."""
        response = client.get("/api/restocking/recommendations?budget=0")
        assert response.status_code == 200

        data = response.json()
        assert data["items"] == []
        assert data["total_cost"] == 0
        assert data["remaining_budget"] == 0

    def test_recommendations_structure(self, client):
        """Test that recommended items have the expected fields."""
        response = client.get("/api/restocking/recommendations?budget=20000")
        assert response.status_code == 200

        data = response.json()
        assert len(data["items"]) > 0
        for item in data["items"]:
            for field in ["sku", "name", "demand_gap", "quantity", "fully_funded",
                          "unit_cost", "total_cost", "lead_time_days"]:
                assert field in item
            assert item["quantity"] > 0
            assert item["demand_gap"] > 0

    def test_recommendations_stay_within_budget(self, client):
        """Test that total cost never exceeds the budget and sums correctly."""
        for budget in [500, 5000, 20000, 1000000]:
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget
            line_sum = sum(i["total_cost"] for i in data["items"])
            assert abs(data["total_cost"] - line_sum) < 0.01
            assert abs(data["remaining_budget"] - (budget - data["total_cost"])) < 0.01

    def test_recommendations_ranked_by_demand_gap(self, client):
        """Test that items are ordered by demand gap, largest first."""
        data = client.get("/api/restocking/recommendations?budget=1000000").json()
        gaps = [i["demand_gap"] for i in data["items"]]
        assert gaps == sorted(gaps, reverse=True)

    def test_large_budget_fully_funds_every_item(self, client):
        """Test that a very large budget funds each item's whole demand gap."""
        data = client.get("/api/restocking/recommendations?budget=1000000").json()
        assert all(i["fully_funded"] for i in data["items"])
        assert all(i["quantity"] == i["demand_gap"] for i in data["items"])

    def test_items_without_demand_growth_excluded(self, client):
        """Test that SKUs with forecast at or below current demand are skipped."""
        data = client.get("/api/restocking/recommendations?budget=1000000").json()
        skus = [i["sku"] for i in data["items"]]
        assert "MTR-304" not in skus  # decreasing trend, negative gap

    def test_small_budget_partially_funds_top_item(self, client):
        """Test that a tight budget partially funds the item that crosses the line."""
        data = client.get("/api/restocking/recommendations?budget=1000").json()
        assert len(data["items"]) > 0
        assert any(not i["fully_funded"] for i in data["items"])

    def test_negative_budget_rejected(self, client):
        """Test that a negative budget returns 400."""
        response = client.get("/api/restocking/recommendations?budget=-5")
        assert response.status_code == 400
        assert "detail" in response.json()


class TestRestockingOrders:
    """Test suite for submitting and listing restocking orders."""

    def test_no_orders_initially(self, client):
        """Test that the submitted orders list starts empty."""
        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_place_order(self, client):
        """Test submitting an order returns a 201 with prices and lead time."""
        response = client.post("/api/restocking/orders", json={
            "items": [{"sku": "WDG-001", "quantity": 10}, {"sku": "FLT-405", "quantity": 20}],
            "budget": 5000,
        })
        assert response.status_code == 201

        order = response.json()
        assert order["order_number"].startswith("RST-")
        assert order["status"] == "Submitted"
        assert abs(order["total_value"] - (10 * 42.50 + 20 * 8.40)) < 0.01
        # Order lead time is that of its slowest item (WDG-001: 10 days, FLT-405: 5)
        assert order["lead_time_days"] == 10
        assert "T" in order["expected_delivery"]

    def test_placed_order_appears_in_list(self, client):
        """Test that a submitted order is returned by the list endpoint."""
        client.post("/api/restocking/orders", json={"items": [{"sku": "GSK-203", "quantity": 5}]})
        orders = client.get("/api/restocking/orders").json()
        assert len(orders) == 1
        assert orders[0]["items"][0]["sku"] == "GSK-203"

    def test_orders_listed_newest_first(self, client):
        """Test that the newest order comes first."""
        client.post("/api/restocking/orders", json={"items": [{"sku": "GSK-203", "quantity": 1}]})
        client.post("/api/restocking/orders", json={"items": [{"sku": "FLT-405", "quantity": 1}]})
        orders = client.get("/api/restocking/orders").json()
        assert orders[0]["items"][0]["sku"] == "FLT-405"

    def test_client_cannot_override_price(self, client):
        """Test that unit cost is taken from forecast data, not the request."""
        order = client.post("/api/restocking/orders", json={
            "items": [{"sku": "GSK-203", "quantity": 10, "unit_cost": 0.01}],
        }).json()
        assert order["items"][0]["unit_cost"] == 12.75

    def test_empty_order_rejected(self, client):
        """Test that an order with no items returns 400."""
        response = client.post("/api/restocking/orders", json={"items": []})
        assert response.status_code == 400

    def test_unknown_sku_rejected(self, client):
        """Test that an unknown SKU returns 400."""
        response = client.post("/api/restocking/orders", json={"items": [{"sku": "NOPE-1", "quantity": 1}]})
        assert response.status_code == 400
        assert "unknown sku" in response.json()["detail"].lower()

    def test_non_positive_quantity_rejected(self, client):
        """Test that a zero quantity returns 400."""
        response = client.post("/api/restocking/orders", json={"items": [{"sku": "GSK-203", "quantity": 0}]})
        assert response.status_code == 400

    def test_order_over_budget_rejected(self, client):
        """Test that an order exceeding the stated budget returns 400."""
        response = client.post("/api/restocking/orders", json={
            "items": [{"sku": "MTR-304", "quantity": 100}],
            "budget": 100,
        })
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()
