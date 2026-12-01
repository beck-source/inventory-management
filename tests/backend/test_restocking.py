"""
Tests for restocking API endpoints.
"""
import pytest


class TestRestockingRecommendationsEndpoint:
    """Test suite for GET /api/restocking/recommendations."""

    def test_get_recommendations(self, client):
        """Test getting restocking recommendations."""
        response = client.get("/api/restocking/recommendations")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        first_item = data[0]
        assert "sku" in first_item
        assert "name" in first_item
        assert "category" in first_item
        assert "warehouse" in first_item
        assert "current_demand" in first_item
        assert "forecasted_demand" in first_item
        assert "demand_gap" in first_item
        assert "quantity_on_hand" in first_item
        assert "reorder_point" in first_item
        assert "unit_cost" in first_item
        assert "recommended_quantity" in first_item
        assert "recommended_cost" in first_item

    def test_recommendations_only_have_positive_demand_gap(self, client):
        """Test that every recommendation has a positive demand gap."""
        response = client.get("/api/restocking/recommendations")
        data = response.json()

        for item in data:
            assert item["demand_gap"] > 0
            assert item["demand_gap"] == item["forecasted_demand"] - item["current_demand"]

    def test_decreasing_demand_item_excluded(self, client):
        """Test that the one item with decreasing demand (SRV-302) is not recommended."""
        response = client.get("/api/restocking/recommendations")
        data = response.json()

        skus = [item["sku"] for item in data]
        assert "SRV-302" not in skus

    def test_recommendations_sorted_by_demand_gap_descending(self, client):
        """Test that recommendations are ranked by demand gap, biggest first."""
        response = client.get("/api/restocking/recommendations")
        data = response.json()

        gaps = [item["demand_gap"] for item in data]
        assert gaps == sorted(gaps, reverse=True)

    def test_recommended_cost_calculation(self, client):
        """Test that recommended_cost equals unit_cost * recommended_quantity."""
        response = client.get("/api/restocking/recommendations")
        data = response.json()

        for item in data:
            expected_cost = round(item["unit_cost"] * item["recommended_quantity"], 2)
            assert abs(item["recommended_cost"] - expected_cost) < 0.01

    def test_get_recommendations_by_warehouse(self, client):
        """Test filtering recommendations by warehouse."""
        response = client.get("/api/restocking/recommendations?warehouse=Tokyo")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)

        for item in data:
            assert item["warehouse"] == "Tokyo"

    def test_get_recommendations_by_category(self, client):
        """Test filtering recommendations by category."""
        response = client.get("/api/restocking/recommendations?category=Sensors")
        assert response.status_code == 200

        data = response.json()
        for item in data:
            assert item["category"].lower() == "sensors"

    def test_get_recommendations_no_matches_returns_empty_list(self, client):
        """Test that a filter combination with no candidates returns 200 and an empty list."""
        response = client.get(
            "/api/restocking/recommendations?warehouse=Tokyo&category=Circuit Boards"
        )
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert data == []


class TestPlaceRestockingOrderEndpoint:
    """Test suite for POST /api/restocking/order."""

    def test_place_order_success(self, client):
        """Test placing a valid restocking order."""
        response = client.post(
            "/api/restocking/order",
            json={
                "warehouse": "San Francisco",
                "category": "Circuit Boards",
                "items": [{"sku": "PCB-001", "quantity": 150}]
            }
        )
        assert response.status_code == 201

        order = response.json()
        assert order["order_type"] == "Restocking"
        assert order["status"] == "Processing"
        assert order["customer"] == "Internal Restocking Order"
        assert 7 <= order["lead_time_days"] <= 14
        assert order["order_number"] == f"ORD-2025-{int(order['id']):04d}"

        expected_total = round(150 * 24.99, 2)
        assert abs(order["total_value"] - expected_total) < 0.01

    def test_place_order_with_multiple_items(self, client):
        """Test placing a restocking order with multiple items."""
        response = client.post(
            "/api/restocking/order",
            json={
                "items": [
                    {"sku": "PCB-001", "quantity": 10},
                    {"sku": "MCU-401", "quantity": 5}
                ]
            }
        )
        assert response.status_code == 201

        order = response.json()
        assert len(order["items"]) == 2
        skus = [item["sku"] for item in order["items"]]
        assert "PCB-001" in skus
        assert "MCU-401" in skus

    def test_place_order_empty_items_rejected(self, client):
        """Test that placing an order with no items returns 400."""
        response = client.post("/api/restocking/order", json={"items": []})
        assert response.status_code == 400

        data = response.json()
        assert "detail" in data

    def test_place_order_unknown_sku_rejected(self, client):
        """Test that placing an order with an unknown SKU returns 400."""
        response = client.post(
            "/api/restocking/order",
            json={"items": [{"sku": "NOT-A-REAL-SKU", "quantity": 10}]}
        )
        assert response.status_code == 400

        data = response.json()
        assert "detail" in data
        assert "NOT-A-REAL-SKU" in data["detail"]

    def test_sequential_orders_get_sequential_ids(self, client):
        """Test that placing two orders in a row produces sequential IDs."""
        first = client.post(
            "/api/restocking/order",
            json={"items": [{"sku": "MCU-401", "quantity": 1}]}
        ).json()
        second = client.post(
            "/api/restocking/order",
            json={"items": [{"sku": "MCU-401", "quantity": 1}]}
        ).json()

        assert int(second["id"]) == int(first["id"]) + 1
        assert second["order_number"] == f"ORD-2025-{int(second['id']):04d}"

    def test_placed_order_appears_in_orders_list(self, client):
        """Test that a submitted restocking order is visible via GET /api/orders."""
        placed = client.post(
            "/api/restocking/order",
            json={"items": [{"sku": "PCB-002", "quantity": 20}]}
        ).json()

        response = client.get("/api/orders")
        assert response.status_code == 200

        all_order_ids = [order["id"] for order in response.json()]
        assert placed["id"] in all_order_ids
