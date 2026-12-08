"""
Tests for restocking API endpoints.
"""
from datetime import date, timedelta

import pytest

import main


@pytest.fixture(autouse=True)
def clear_submitted_orders():
    """Submitted orders are module-level state; reset around every test."""
    main.submitted_orders.clear()
    yield
    main.submitted_orders.clear()


class TestRestockingEndpoints:
    """Test suite for restock order endpoints."""

    def test_create_restock_order(self, client):
        """Totals use server-side prices and lead time is the max across items."""
        forecasts = {f["item_sku"]: f for f in client.get("/api/demand").json()}
        a, b = forecasts["WDG-001"], forecasts["CTL-330"]

        response = client.post("/api/restocking/orders", json={
            "budget": 100000,
            "items": [
                {"sku": "WDG-001", "quantity": 10},
                {"sku": "CTL-330", "quantity": 2},
            ],
        })
        assert response.status_code == 201

        order = response.json()
        expected_total = 10 * a["unit_cost"] + 2 * b["unit_cost"]
        assert abs(order["total_value"] - expected_total) < 0.01
        assert order["status"] == "Submitted"
        assert order["budget"] == 100000
        assert order["order_number"].startswith(f"RST-{date.today().year}-")
        assert len(order["items"]) == 2

        max_lead = max(a["lead_time_days"], b["lead_time_days"])
        assert order["lead_time_days"] == max_lead
        assert order["order_date"] == date.today().isoformat()
        assert order["expected_delivery"] == (date.today() + timedelta(days=max_lead)).isoformat()

    def test_create_restock_order_over_budget(self, client):
        """An order costing more than the budget is rejected."""
        response = client.post("/api/restocking/orders", json={
            "budget": 1,
            "items": [{"sku": "WDG-001", "quantity": 10}],
        })
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()
        assert client.get("/api/restocking/orders").json() == []

    def test_create_restock_order_unknown_sku(self, client):
        """Unknown SKUs return 404."""
        response = client.post("/api/restocking/orders", json={
            "budget": 100000,
            "items": [{"sku": "NOPE-999", "quantity": 1}],
        })
        assert response.status_code == 404

    def test_create_restock_order_empty_items(self, client):
        """An order with no items is invalid."""
        response = client.post("/api/restocking/orders", json={"budget": 1000, "items": []})
        assert response.status_code == 422

    def test_create_restock_order_non_positive_quantity(self, client):
        """Quantities must be positive."""
        response = client.post("/api/restocking/orders", json={
            "budget": 1000,
            "items": [{"sku": "WDG-001", "quantity": 0}],
        })
        assert response.status_code == 422

    def test_create_restock_order_exact_budget(self, client):
        """A total equal to the budget is allowed (boundary)."""
        unit_cost = {f["item_sku"]: f for f in client.get("/api/demand").json()}["WDG-001"]["unit_cost"]
        response = client.post("/api/restocking/orders", json={
            "budget": round(unit_cost * 3, 2),
            "items": [{"sku": "WDG-001", "quantity": 3}],
        })
        assert response.status_code == 201

    def test_create_restock_order_negative_budget(self, client):
        """A negative budget is invalid."""
        response = client.post("/api/restocking/orders", json={
            "budget": -1,
            "items": [{"sku": "WDG-001", "quantity": 1}],
        })
        assert response.status_code == 422

    def test_create_restock_order_duplicate_sku(self, client):
        """The same SKU twice in one request is rejected and nothing is stored."""
        response = client.post("/api/restocking/orders", json={
            "budget": 100000,
            "items": [{"sku": "WDG-001", "quantity": 1}, {"sku": "WDG-001", "quantity": 2}],
        })
        assert response.status_code == 422
        assert client.get("/api/restocking/orders").json() == []

    def test_get_restock_orders_newest_first(self, client):
        """Submitted orders are listed, newest first."""
        for sku in ["WDG-001", "BRG-102"]:
            client.post("/api/restocking/orders", json={
                "budget": 100000,
                "items": [{"sku": sku, "quantity": 1}],
            })

        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]["items"][0]["sku"] == "BRG-102"
        assert data[1]["items"][0]["sku"] == "WDG-001"

    def test_restock_orders_do_not_affect_existing_orders(self, client):
        """Restock orders stay out of /api/orders."""
        before = len(client.get("/api/orders").json())
        client.post("/api/restocking/orders", json={
            "budget": 100000,
            "items": [{"sku": "WDG-001", "quantity": 1}],
        })
        assert len(client.get("/api/orders").json()) == before
