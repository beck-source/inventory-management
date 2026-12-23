"""
Tests for restocking order endpoints and the unit_cost field on demand forecasts.
"""
from datetime import date, timedelta

import pytest

# conftest.py already puts server/ on sys.path; importing main here gives access
# to the module-level restocking_orders list so tests can reset it.
import main

from main import RESTOCK_LEAD_TIME_DAYS


@pytest.fixture(autouse=True)
def reset_restocking_orders():
    """Clear the in-memory order list so each test starts empty."""
    main.restocking_orders.clear()
    yield
    main.restocking_orders.clear()


class TestDemandUnitCost:
    """unit_cost is exposed on demand forecasts."""

    def test_every_forecast_has_positive_unit_cost(self, client):
        response = client.get("/api/demand")
        assert response.status_code == 200

        data = response.json()
        assert len(data) > 0
        for forecast in data:
            assert "unit_cost" in forecast
            assert forecast["unit_cost"] > 0


class TestCreateRestockingOrder:
    """POST /api/restocking-orders."""

    def test_valid_order_is_created_with_server_prices(self, client):
        response = client.post(
            "/api/restocking-orders",
            json={"items": [{"sku": "WDG-001", "quantity": 10}, {"sku": "GSK-203", "quantity": 4}]},
        )
        assert response.status_code == 201

        order = response.json()
        assert order["order_number"] == "RST-0001"
        assert order["status"] == "Submitted"
        assert order["lead_time_days"] == RESTOCK_LEAD_TIME_DAYS

        # Totals are computed from forecast unit_cost values on the server
        assert order["items"][0]["sku"] == "WDG-001"
        assert order["items"][0]["unit_cost"] == 24.99
        assert order["items"][0]["line_total"] == round(10 * 24.99, 2)
        assert order["total_cost"] == round(10 * 24.99 + 4 * 8.75, 2)

    def test_expected_delivery_is_submission_plus_lead_time(self, client):
        response = client.post(
            "/api/restocking-orders",
            json={"items": [{"sku": "WDG-001", "quantity": 1}]},
        )
        order = response.json()

        submitted = date.fromisoformat(order["submitted_date"])
        expected = date.fromisoformat(order["expected_delivery"])
        assert submitted == date.today()
        assert expected - submitted == timedelta(days=RESTOCK_LEAD_TIME_DAYS)

    def test_client_supplied_prices_are_ignored(self, client):
        # Extra price fields in the request body must not affect the total
        response = client.post(
            "/api/restocking-orders",
            json={"items": [{"sku": "WDG-001", "quantity": 1, "unit_cost": 0.01}]},
        )
        assert response.status_code == 201
        assert response.json()["total_cost"] == 24.99

    def test_empty_items_rejected(self, client):
        response = client.post("/api/restocking-orders", json={"items": []})
        assert response.status_code == 400

    def test_unknown_sku_rejected(self, client):
        response = client.post(
            "/api/restocking-orders",
            json={"items": [{"sku": "NOPE-999", "quantity": 1}]},
        )
        assert response.status_code == 400
        assert "Unknown SKU" in response.json()["detail"]

    @pytest.mark.parametrize("quantity", [0, -5])
    def test_non_positive_quantity_rejected(self, client, quantity):
        response = client.post(
            "/api/restocking-orders",
            json={"items": [{"sku": "WDG-001", "quantity": quantity}]},
        )
        assert response.status_code == 400

    def test_oversized_quantity_rejected(self, client):
        # Above the per-line maximum; a huge integer would overflow line_total
        response = client.post(
            "/api/restocking-orders",
            json={"items": [{"sku": "WDG-001", "quantity": 10**12}]},
        )
        assert response.status_code == 400
        assert "exceeds the maximum" in response.json()["detail"]
        assert client.get("/api/restocking-orders").json() == []

    def test_duplicate_sku_rejected(self, client):
        response = client.post(
            "/api/restocking-orders",
            json={"items": [{"sku": "WDG-001", "quantity": 1}, {"sku": "WDG-001", "quantity": 2}]},
        )
        assert response.status_code == 400
        assert "Duplicate" in response.json()["detail"]

    def test_rejected_order_is_not_stored(self, client):
        client.post("/api/restocking-orders", json={"items": [{"sku": "NOPE-999", "quantity": 1}]})
        assert client.get("/api/restocking-orders").json() == []


class TestListRestockingOrders:
    """GET /api/restocking-orders."""

    def test_empty_list_initially(self, client):
        response = client.get("/api/restocking-orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_orders_listed_newest_first(self, client):
        client.post("/api/restocking-orders", json={"items": [{"sku": "WDG-001", "quantity": 1}]})
        client.post("/api/restocking-orders", json={"items": [{"sku": "CTL-330", "quantity": 1}]})

        data = client.get("/api/restocking-orders").json()
        assert [o["order_number"] for o in data] == ["RST-0002", "RST-0001"]
