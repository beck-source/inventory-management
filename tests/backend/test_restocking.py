"""
Tests for restocking API endpoints and the demand-forecast cost/lead-time fields.
"""
import pytest


def _catalog(client):
    """Demand forecasts keyed by SKU (the server-side price/lead-time catalog)."""
    return {item["item_sku"]: item for item in client.get("/api/demand").json()}


class TestDemandCostFields:
    """Demand forecasts must carry the data restocking depends on."""

    def test_demand_includes_cost_and_lead_time(self, client):
        """Test that every demand forecast has unit_cost and lead_time_days."""
        response = client.get("/api/demand")
        assert response.status_code == 200

        for item in response.json():
            assert isinstance(item["unit_cost"], (int, float))
            assert isinstance(item["lead_time_days"], int)
            assert item["unit_cost"] > 0
            # Matches the 7-14 day range observed in historical orders
            assert 7 <= item["lead_time_days"] <= 14


class TestRestockingEndpoints:
    """Test suite for restocking order endpoints."""

    def test_create_restock_order(self, client):
        """Test the happy path: cost is computed server-side and order is listed."""
        catalog = _catalog(client)
        payload = {
            "items": [
                {"item_sku": "WDG-001", "quantity": 10},
                {"item_sku": "GSK-203", "quantity": 20},
            ],
            "budget": 100000,
        }
        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        expected_total = 10 * catalog["WDG-001"]["unit_cost"] + 20 * catalog["GSK-203"]["unit_cost"]
        assert abs(order["total_cost"] - expected_total) < 0.01
        assert order["status"] == "Submitted"
        assert len(order["items"]) == 2

        # Appears in the list; assert on the returned id, not list length,
        # because the in-memory list is shared across the whole test run.
        listed = client.get("/api/restocking-orders").json()
        assert order["id"] in [o["id"] for o in listed]

    def test_lead_time_is_max_across_items(self, client):
        """Test that order lead time is the slowest item's lead time."""
        catalog = _catalog(client)
        payload = {
            "items": [
                {"item_sku": "FLT-405", "quantity": 1},
                {"item_sku": "MTR-304", "quantity": 1},
            ],
            "budget": 100000,
        }
        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        expected = max(catalog["FLT-405"]["lead_time_days"], catalog["MTR-304"]["lead_time_days"])
        assert order["lead_time_days"] == expected
        assert "T" in order["expected_delivery"]

    def test_client_cannot_set_price(self, client):
        """Test that a client-supplied unit_cost is ignored."""
        catalog = _catalog(client)
        payload = {
            "items": [{"item_sku": "BRG-102", "quantity": 2, "unit_cost": 0.01}],
            "budget": 100000,
        }
        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 201
        assert abs(response.json()["total_cost"] - 2 * catalog["BRG-102"]["unit_cost"]) < 0.01

    def test_restock_order_over_budget(self, client):
        """Test that an order exceeding the budget is rejected."""
        payload = {"items": [{"item_sku": "MTR-304", "quantity": 100}], "budget": 10}
        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()

    def test_restock_order_unknown_sku(self, client):
        """Test that an unknown SKU is rejected."""
        payload = {"items": [{"item_sku": "NOPE-999", "quantity": 1}], "budget": 100000}
        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 400
        assert "unknown" in response.json()["detail"].lower()

    @pytest.mark.parametrize("items", [
        [],
        [{"item_sku": "WDG-001", "quantity": 0}],
        [{"item_sku": "WDG-001", "quantity": -5}],
    ])
    def test_restock_order_invalid_items(self, client, items):
        """Test that empty item lists and non-positive quantities fail validation."""
        response = client.post("/api/restocking-orders", json={"items": items, "budget": 100000})
        assert response.status_code == 422

    def test_restock_orders_do_not_affect_existing_orders(self, client):
        """Test that submitted restock orders stay out of orders and dashboard totals."""
        before_orders = len(client.get("/api/orders").json())
        before_summary = client.get("/api/dashboard/summary").json()

        client.post(
            "/api/restocking-orders",
            json={"items": [{"item_sku": "WDG-001", "quantity": 1}], "budget": 100000},
        )

        assert len(client.get("/api/orders").json()) == before_orders
        assert client.get("/api/dashboard/summary").json() == before_summary

    def test_restock_orders_newest_first(self, client):
        """Test that the list is sorted newest first."""
        listed = client.get("/api/restocking-orders").json()
        stamps = [o["submitted_at"] for o in listed]
        assert stamps == sorted(stamps, reverse=True)
