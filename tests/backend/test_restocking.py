"""
Tests for restocking order API endpoints.
"""
from datetime import datetime, timedelta

import pytest

import main


@pytest.fixture(autouse=True)
def reset_restocking_orders():
    """Clear in-memory restocking orders before and after each test.

    Module state persists across TestClient instances, so without this an order
    created in one test would leak into the next. Uses .clear() (not reassignment)
    so the list object the routes reference is the one that gets emptied.
    """
    main.restocking_orders.clear()
    yield
    main.restocking_orders.clear()


def post_order(client, items, budget=100000):
    return client.post("/api/restocking-orders", json={"budget": budget, "items": items})


class TestRestockingEndpoints:
    """Test suite for restocking order endpoints."""

    def test_get_restocking_orders_initially_empty(self, client):
        """Test that no restocking orders exist before any are submitted."""
        response = client.get("/api/restocking-orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_restocking_order(self, client):
        """Test submitting a valid restocking order."""
        response = post_order(client, [{"sku": "WDG-001", "quantity": 10}], budget=1000)
        assert response.status_code == 201

        order = response.json()
        assert order["status"] == "Submitted"
        assert order["order_number"] == f"RST-{datetime.now().year}-0001"
        assert abs(order["total_cost"] - 245.0) < 0.01
        assert order["lead_time_days"] == 7
        assert order["budget"] == 1000

        item = order["items"][0]
        assert item["sku"] == "WDG-001"
        assert item["name"] == "Industrial Widget Type A"
        assert item["quantity"] == 10
        assert abs(item["unit_cost"] - 24.5) < 0.01
        assert abs(item["line_total"] - 245.0) < 0.01

    def test_lead_time_is_max_of_items(self, client):
        """Test that order lead time is the longest item lead time."""
        response = post_order(client, [
            {"sku": "WDG-001", "quantity": 1},  # 7 days
            {"sku": "CTL-330", "quantity": 1},  # 18 days
        ])
        assert response.status_code == 201

        order = response.json()
        assert order["lead_time_days"] == 18
        delta = datetime.fromisoformat(order["expected_delivery"]) - datetime.fromisoformat(order["submitted_at"])
        assert delta == timedelta(days=18)

    def test_server_uses_data_unit_cost(self, client):
        """Test that a client-supplied unit_cost is ignored."""
        response = post_order(client, [{"sku": "WDG-001", "quantity": 1, "unit_cost": 0.01}])
        assert response.status_code == 201
        assert abs(response.json()["items"][0]["unit_cost"] - 24.5) < 0.01

    def test_restocking_orders_listed_newest_first(self, client):
        """Test that listed orders are newest first with sequential numbers."""
        post_order(client, [{"sku": "WDG-001", "quantity": 1}])
        post_order(client, [{"sku": "GSK-203", "quantity": 1}])

        response = client.get("/api/restocking-orders")
        assert response.status_code == 200

        data = response.json()
        assert len(data) == 2
        assert data[0]["id"] == "2"
        assert data[0]["order_number"].endswith("-0002")
        assert data[1]["id"] == "1"

    def test_create_order_empty_items_returns_400(self, client):
        """Test that an order with no items is rejected."""
        response = post_order(client, [])
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_create_order_unknown_sku_returns_400(self, client):
        """Test that an unknown SKU is rejected."""
        response = post_order(client, [{"sku": "NOPE-999", "quantity": 1}])
        assert response.status_code == 400
        assert "unknown sku" in response.json()["detail"].lower()

    def test_create_order_duplicate_sku_returns_400(self, client):
        """Test that the same SKU twice is rejected."""
        response = post_order(client, [
            {"sku": "WDG-001", "quantity": 1},
            {"sku": "WDG-001", "quantity": 2},
        ])
        assert response.status_code == 400
        assert "duplicate" in response.json()["detail"].lower()

    def test_create_order_over_budget_returns_400(self, client):
        """Test that an order exceeding the budget is rejected and not stored."""
        response = post_order(client, [{"sku": "WDG-001", "quantity": 150}], budget=100)
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()
        assert client.get("/api/restocking-orders").json() == []

    def test_create_order_zero_quantity_returns_422(self, client):
        """Test that a non-positive quantity fails validation."""
        response = post_order(client, [{"sku": "WDG-001", "quantity": 0}])
        assert response.status_code == 422

    def test_create_order_non_positive_budget_returns_422(self, client):
        """Test that a non-positive budget fails validation."""
        response = post_order(client, [{"sku": "WDG-001", "quantity": 1}], budget=0)
        assert response.status_code == 422

    def test_restocking_order_does_not_affect_orders_or_dashboard(self, client):
        """Test that submitted restocking orders stay out of orders and dashboard counts."""
        orders_before = len(client.get("/api/orders").json())
        summary_before = client.get("/api/dashboard/summary").json()

        assert post_order(client, [{"sku": "WDG-001", "quantity": 1}]).status_code == 201

        assert len(client.get("/api/orders").json()) == orders_before
        assert client.get("/api/dashboard/summary").json() == summary_before


class TestRestockingValidationLimits:
    """Guards against inf/huge values that previously could be stored and break later GETs."""

    def test_infinite_budget_rejected(self, client):
        # Raw body: 1e309 is valid JSON that Python parses as inf
        response = client.post(
            "/api/restocking-orders",
            content='{"budget": 1e309, "items": [{"sku": "WDG-001", "quantity": 1}]}',
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 422
        assert client.get("/api/restocking-orders").status_code == 200
        assert client.get("/api/restocking-orders").json() == []

    def test_oversized_quantity_rejected(self, client):
        response = client.post(
            "/api/restocking-orders",
            json={"budget": 1000, "items": [{"sku": "WDG-001", "quantity": 10**400}]},
        )
        assert response.status_code == 422

    def test_exact_fit_budget_accepted(self, client):
        # WDG-001 costs 24.50, so 10 units total exactly 245.00
        response = client.post(
            "/api/restocking-orders",
            json={"budget": 245, "items": [{"sku": "WDG-001", "quantity": 10}]},
        )
        assert response.status_code == 201

    def test_fractional_budget_accepted(self, client):
        # JPY-derived budgets are fractional USD; GSK-203 x3 = 26.25
        response = client.post(
            "/api/restocking-orders",
            json={"budget": 33.33, "items": [{"sku": "GSK-203", "quantity": 3}]},
        )
        assert response.status_code == 201
