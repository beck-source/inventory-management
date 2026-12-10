"""
Tests for restocking API endpoints.
"""
from datetime import date, timedelta

import pytest

import main


@pytest.fixture(autouse=True)
def reset_restock_orders():
    """Clear the in-memory restock orders so tests don't leak state into each other."""
    main.restock_orders.clear()
    yield
    main.restock_orders.clear()


def get_plan(client, budget=None):
    url = "/api/restocking/recommendations"
    if budget is not None:
        url += f"?budget={budget}"
    response = client.get(url)
    assert response.status_code == 200
    return response.json()


class TestRestockRecommendationsEndpoints:
    """Test suite for restocking recommendation endpoints."""

    def test_get_recommendations_structure(self, client):
        """Test that the recommendation plan has the expected structure."""
        data = get_plan(client, 50000)

        for field in ["budget", "max_budget", "total_cost", "remaining_budget", "items"]:
            assert field in data
        assert isinstance(data["items"], list)
        assert len(data["items"]) > 0

        for item in data["items"]:
            for field in ["sku", "name", "category", "warehouse", "trend", "quantity_on_hand",
                          "reorder_point", "forecasted_demand", "shortfall",
                          "recommended_quantity", "unit_cost", "line_total", "lead_time_days"]:
                assert field in item
            assert isinstance(item["recommended_quantity"], int)
            assert 0 < item["recommended_quantity"] <= item["shortfall"]

    def test_recommendations_within_budget(self, client):
        """Test that the planned spend never exceeds the budget."""
        for budget in [0, 100, 5000, 25000, 50000, 100000]:
            data = get_plan(client, budget)
            assert data["total_cost"] <= budget
            assert abs(data["remaining_budget"] - (budget - data["total_cost"])) < 0.01

    def test_recommendations_line_total_calculation(self, client):
        """Test that line totals and plan totals add up."""
        data = get_plan(client, 50000)

        for item in data["items"]:
            assert abs(item["line_total"] - item["recommended_quantity"] * item["unit_cost"]) < 0.01
        assert abs(data["total_cost"] - sum(i["line_total"] for i in data["items"])) < 0.01

    def test_recommendations_sorted_by_shortfall(self, client):
        """Test that items are ordered by biggest shortfall first."""
        data = get_plan(client)
        shortfalls = [item["shortfall"] for item in data["items"]]
        assert shortfalls == sorted(shortfalls, reverse=True)

    def test_shortfall_calculation(self, client):
        """Test shortfall = forecast + reorder point - on hand, and matches inventory."""
        inventory = {i["sku"]: i for i in client.get("/api/inventory").json()}
        data = get_plan(client)

        for item in data["items"]:
            inv = inventory[item["sku"]]
            assert item["quantity_on_hand"] == inv["quantity_on_hand"]
            assert item["unit_cost"] == inv["unit_cost"]
            expected = item["forecasted_demand"] + inv["reorder_point"] - inv["quantity_on_hand"]
            assert item["shortfall"] == expected
            assert item["shortfall"] > 0

    def test_omitted_budget_restocks_everything(self, client):
        """Test that omitting the budget recommends every full shortfall."""
        data = get_plan(client)

        assert data["budget"] == data["max_budget"]
        assert data["max_budget"] % 1000 == 0
        assert data["max_budget"] >= data["total_cost"]
        for item in data["items"]:
            assert item["recommended_quantity"] == item["shortfall"]

    def test_zero_budget_recommends_nothing(self, client):
        """Test that a zero budget returns no items."""
        data = get_plan(client, 0)
        assert data["items"] == []
        assert data["total_cost"] == 0

    def test_partial_quantity_at_budget_edge(self, client):
        """Test that the top item gets a partial quantity when only part of it fits."""
        top = get_plan(client)["items"][0]
        budget = top["unit_cost"] * (top["shortfall"] - 1)

        data = get_plan(client, budget)
        first = data["items"][0]
        assert first["sku"] == top["sku"]
        assert first["recommended_quantity"] == top["shortfall"] - 1

    def test_negative_budget_rejected(self, client):
        """Test that a negative budget is a validation error."""
        response = client.get("/api/restocking/recommendations?budget=-1")
        assert response.status_code == 422

    def test_infinite_budget_rejected(self, client):
        """Test that an infinite budget is a validation error, not a server error."""
        response = client.get("/api/restocking/recommendations?budget=inf")
        assert response.status_code == 422

    def test_exact_budget_buys_exact_units(self, client):
        """Test that a budget equal to N units of the top item buys all N (no float under-fill)."""
        top = get_plan(client)["items"][0]
        for units in range(1, top["shortfall"] + 1):
            budget = round(units * top["unit_cost"], 2)
            first = get_plan(client, budget)["items"][0]
            assert first["sku"] == top["sku"]
            assert first["recommended_quantity"] == units

    def test_recommendation_lead_times(self, client):
        """Test that each item's lead time comes from its category."""
        data = get_plan(client)
        for item in data["items"]:
            expected = main.CATEGORY_LEAD_TIME_DAYS.get(item["category"], main.DEFAULT_LEAD_TIME_DAYS)
            assert item["lead_time_days"] == expected


class TestRestockOrdersEndpoints:
    """Test suite for restocking order endpoints."""

    def place_recommended_order(self, client, budget):
        plan = get_plan(client, budget)
        payload = {
            "budget": budget,
            "items": [{"sku": i["sku"], "quantity": i["recommended_quantity"]} for i in plan["items"]]
        }
        return plan, client.post("/api/restocking/orders", json=payload)

    def test_get_restock_orders_empty(self, client):
        """Test that no orders exist before any are placed."""
        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_restock_order(self, client):
        """Test placing an order built from the recommendations."""
        plan, response = self.place_recommended_order(client, 50000)
        assert response.status_code == 201

        order = response.json()
        assert order["order_number"] == "RST-0001"
        assert order["status"] == "Submitted"
        assert order["budget"] == 50000
        assert len(order["items"]) == len(plan["items"])
        assert abs(order["total_value"] - plan["total_cost"]) < 0.01

    def test_restock_order_lead_time_and_delivery(self, client):
        """Test lead time is the slowest category and delivery = submitted + lead time."""
        _, response = self.place_recommended_order(client, 50000)
        order = response.json()

        expected_lead = max(
            main.CATEGORY_LEAD_TIME_DAYS.get(i["category"], main.DEFAULT_LEAD_TIME_DAYS)
            for i in order["items"]
        )
        assert order["lead_time_days"] == expected_lead
        assert order["submitted_date"] == date.today().isoformat()
        assert order["expected_delivery"] == (date.today() + timedelta(days=expected_lead)).isoformat()

    def test_restock_order_uses_server_prices(self, client):
        """Test that unit costs come from inventory, not the request."""
        inventory = {i["sku"]: i for i in client.get("/api/inventory").json()}
        response = client.post("/api/restocking/orders", json={
            "budget": 10000,
            "items": [{"sku": "PSU-501", "quantity": 10, "unit_cost": 0.01}]
        })
        assert response.status_code == 201

        item = response.json()["items"][0]
        assert item["unit_cost"] == inventory["PSU-501"]["unit_cost"]
        assert abs(item["line_total"] - 10 * inventory["PSU-501"]["unit_cost"]) < 0.01

    def test_get_restock_orders_newest_first(self, client):
        """Test that submitted orders are listed newest first."""
        self.place_recommended_order(client, 10000)
        self.place_recommended_order(client, 20000)

        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        numbers = [o["order_number"] for o in response.json()]
        assert numbers == ["RST-0002", "RST-0001"]

    def test_create_restock_order_unknown_sku(self, client):
        """Test that an unknown SKU returns 404."""
        response = client.post("/api/restocking/orders", json={
            "budget": 1000, "items": [{"sku": "NOPE-999", "quantity": 1}]
        })
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_restock_order_over_budget(self, client):
        """Test that an order costing more than the budget returns 400."""
        response = client.post("/api/restocking/orders", json={
            "budget": 10, "items": [{"sku": "PSU-501", "quantity": 100}]
        })
        assert response.status_code == 400
        assert client.get("/api/restocking/orders").json() == []

    def test_create_restock_order_duplicate_sku(self, client):
        """Test that the same SKU on two lines is rejected."""
        response = client.post("/api/restocking/orders", json={
            "budget": 10000,
            "items": [{"sku": "PSU-501", "quantity": 1}, {"sku": "PSU-501", "quantity": 2}]
        })
        assert response.status_code == 400
        assert client.get("/api/restocking/orders").json() == []

    def test_create_restock_order_validation(self, client):
        """Test that empty items and non-positive quantities are rejected."""
        empty = client.post("/api/restocking/orders", json={"budget": 1000, "items": []})
        assert empty.status_code == 422

        zero = client.post("/api/restocking/orders", json={
            "budget": 1000, "items": [{"sku": "PSU-501", "quantity": 0}]
        })
        assert zero.status_code == 422
