"""
Tests for restocking API endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def clear_restock_orders():
    """Submitted orders live in module state, so reset them around every test."""
    main.restock_orders.clear()
    yield
    main.restock_orders.clear()


class TestRestockRecommendations:
    """Test suite for the restocking recommendation endpoint."""

    def test_recommendations_structure(self, client):
        """Test the response shape and item fields."""
        response = client.get("/api/restocking/recommendations?budget=100000")
        assert response.status_code == 200

        data = response.json()
        for field in ["budget", "total_cost", "remaining_budget", "items"]:
            assert field in data
        assert len(data["items"]) > 0

        for item in data["items"]:
            for field in ["item_sku", "item_name", "trend", "forecasted_demand",
                          "quantity_on_hand", "shortfall", "quantity", "unit_cost",
                          "line_total", "lead_time_days"]:
                assert field in item

    def test_zero_budget_recommends_nothing(self, client):
        """Test that a zero budget yields no items."""
        response = client.get("/api/restocking/recommendations?budget=0")
        assert response.status_code == 200

        data = response.json()
        assert data["items"] == []
        assert data["total_cost"] == 0
        assert data["remaining_budget"] == 0

    def test_negative_budget_rejected(self, client):
        """Test that a negative budget is a bad request."""
        response = client.get("/api/restocking/recommendations?budget=-1")
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_total_never_exceeds_budget(self, client):
        """Test that the recommended total stays within the budget at every level."""
        for budget in [1, 500, 5000, 25000, 100000, 500000]:
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget
            assert abs(data["total_cost"] + data["remaining_budget"] - budget) < 0.01

    def test_totals_match_line_items(self, client):
        """Test that line totals and the order total are consistent."""
        data = client.get("/api/restocking/recommendations?budget=100000").json()

        for item in data["items"]:
            assert abs(item["line_total"] - item["quantity"] * item["unit_cost"]) < 0.01
        assert abs(data["total_cost"] - sum(i["line_total"] for i in data["items"])) < 0.01

    def test_items_ranked_by_shortfall(self, client):
        """Test that, with a large budget, items come back largest shortfall first."""
        data = client.get("/api/restocking/recommendations?budget=500000").json()

        shortfalls = [item["shortfall"] for item in data["items"]]
        assert shortfalls == sorted(shortfalls, reverse=True)

    def test_quantity_never_exceeds_shortfall(self, client):
        """Test that nothing is ordered beyond the forecast shortfall."""
        data = client.get("/api/restocking/recommendations?budget=500000").json()

        for item in data["items"]:
            assert 0 < item["quantity"] <= item["shortfall"]
            assert item["shortfall"] == item["forecasted_demand"] - item["quantity_on_hand"]

    def test_small_budget_trims_quantity(self, client):
        """Test that an unaffordable shortfall is trimmed to what the budget buys."""
        data = client.get("/api/restocking/recommendations?budget=1000").json()

        assert len(data["items"]) > 0
        assert all(item["quantity"] < item["shortfall"] for item in data["items"])

    def test_items_without_shortfall_excluded(self, client):
        """Test that items already covered by stock are not recommended."""
        data = client.get("/api/restocking/recommendations?budget=500000").json()

        skus = {item["item_sku"] for item in data["items"]}
        # PSU-501 has 420 on hand against a forecast of 252
        assert "PSU-501" not in skus


class TestRestockOrders:
    """Test suite for submitting and listing restocking orders."""

    def test_orders_start_empty(self, client):
        """Test that no orders exist before one is submitted."""
        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_order(self, client):
        """Test that an order is created and priced from server data."""
        payload = {
            "budget": 50000,
            "items": [{"sku": "WDG-001", "quantity": 100}, {"sku": "MTR-304", "quantity": 2}],
        }
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["status"] == "Submitted"
        assert order["order_number"].startswith("RST-")
        assert len(order["items"]) == 2
        assert abs(order["total_value"] - (100 * 42.50 + 2 * 385.00)) < 0.01

    def test_lead_time_is_slowest_item(self, client):
        """Test that the order lead time is the longest item lead time."""
        payload = {
            "budget": 50000,
            "items": [{"sku": "WDG-001", "quantity": 10}, {"sku": "MTR-304", "quantity": 1}],
        }
        order = client.post("/api/restocking/orders", json=payload).json()

        item_lead_times = [item["lead_time_days"] for item in order["items"]]
        assert order["lead_time_days"] == max(item_lead_times)
        # MTR-304 has the longest lead time of the two
        assert order["lead_time_days"] == 35

    def test_expected_delivery_is_date_after_submission(self, client):
        """Test that the expected delivery is an ISO date after the submission date."""
        payload = {"budget": 50000, "items": [{"sku": "WDG-001", "quantity": 10}]}
        order = client.post("/api/restocking/orders", json=payload).json()

        assert len(order["expected_delivery"]) == 10
        assert order["expected_delivery"] > order["submitted_date"][:10]

    def test_created_order_is_listed(self, client):
        """Test that a submitted order shows up in the orders list."""
        payload = {"budget": 50000, "items": [{"sku": "WDG-001", "quantity": 10}]}
        created = client.post("/api/restocking/orders", json=payload).json()

        orders = client.get("/api/restocking/orders").json()
        assert len(orders) == 1
        assert orders[0]["id"] == created["id"]

    def test_orders_listed_newest_first(self, client):
        """Test that the most recent order comes first."""
        payload = {"budget": 50000, "items": [{"sku": "WDG-001", "quantity": 10}]}
        first = client.post("/api/restocking/orders", json=payload).json()
        second = client.post("/api/restocking/orders", json=payload).json()

        orders = client.get("/api/restocking/orders").json()
        assert [o["id"] for o in orders] == [second["id"], first["id"]]
        assert first["order_number"] != second["order_number"]

    def test_order_over_budget_rejected(self, client):
        """Test that an order costing more than its budget is rejected and not stored."""
        payload = {"budget": 10, "items": [{"sku": "WDG-001", "quantity": 100}]}
        response = client.post("/api/restocking/orders", json=payload)

        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()
        assert client.get("/api/restocking/orders").json() == []

    def test_empty_order_rejected(self, client):
        """Test that an order without items is rejected."""
        response = client.post("/api/restocking/orders", json={"budget": 1000, "items": []})
        assert response.status_code == 400

    def test_unknown_sku_rejected(self, client):
        """Test that an unknown SKU is rejected."""
        payload = {"budget": 1000, "items": [{"sku": "NOPE-999", "quantity": 1}]}
        response = client.post("/api/restocking/orders", json=payload)

        assert response.status_code == 400
        assert "NOPE-999" in response.json()["detail"]

    @pytest.mark.parametrize("quantity", [0, -5])
    def test_non_positive_quantity_rejected(self, client, quantity):
        """Test that zero or negative quantities are rejected."""
        payload = {"budget": 1000, "items": [{"sku": "WDG-001", "quantity": quantity}]}
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 400

    def test_invalid_body_returns_validation_error(self, client):
        """Test that a malformed body fails Pydantic validation."""
        response = client.post("/api/restocking/orders", json={"items": []})
        assert response.status_code == 422


class TestDemandForecastPricing:
    """Test suite for the pricing fields added to demand forecasts."""

    def test_forecasts_include_restocking_fields(self, client):
        """Test that every forecast carries cost, stock and lead time."""
        data = client.get("/api/demand").json()

        for forecast in data:
            assert forecast["unit_cost"] > 0
            assert isinstance(forecast["quantity_on_hand"], int)
            assert forecast["quantity_on_hand"] >= 0
            assert isinstance(forecast["lead_time_days"], int)
            assert forecast["lead_time_days"] > 0
