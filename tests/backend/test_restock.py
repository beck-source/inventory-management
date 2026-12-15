"""
Tests for restocking order endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def clear_restock_orders():
    """Orders live in module-level memory, so reset around each test for isolation."""
    main.restock_orders.clear()
    yield
    main.restock_orders.clear()


def _forecast(sku):
    return next(f for f in main.demand_forecasts if f["item_sku"] == sku)


class TestDemandRestockTerms:
    def test_forecasts_include_cost_and_lead_time(self, client):
        data = client.get("/api/demand").json()
        for forecast in data:
            assert forecast["unit_cost"] > 0
            assert forecast["lead_time_days"] > 0


class TestCreateRestockOrder:
    def test_create_order_success(self, client):
        wdg = _forecast("WDG-001")
        response = client.post("/api/restock-orders", json={
            "budget": 10000,
            "items": [{"sku": "WDG-001", "quantity": 100}],
        })
        assert response.status_code == 201

        order = response.json()
        assert order["status"] == "Submitted"
        assert order["order_number"].startswith("RST-")
        assert order["total_value"] == round(wdg["unit_cost"] * 100, 2)
        assert order["lead_time_days"] == wdg["lead_time_days"]
        assert order["items"][0]["sku"] == "WDG-001"
        assert "expected_delivery" in order and "submitted_at" in order

    def test_lead_time_is_slowest_item(self, client):
        slow = _forecast("MTR-304")
        fast = _forecast("GSK-203")
        assert slow["lead_time_days"] > fast["lead_time_days"]

        response = client.post("/api/restock-orders", json={
            "budget": 100000,
            "items": [
                {"sku": "GSK-203", "quantity": 10},
                {"sku": "MTR-304", "quantity": 1},
            ],
        })
        assert response.status_code == 201
        assert response.json()["lead_time_days"] == slow["lead_time_days"]

    def test_over_budget_rejected(self, client):
        response = client.post("/api/restock-orders", json={
            "budget": 1,
            "items": [{"sku": "WDG-001", "quantity": 100}],
        })
        assert response.status_code == 400
        assert client.get("/api/restock-orders").json() == []

    def test_empty_items_rejected(self, client):
        response = client.post("/api/restock-orders", json={"budget": 1000, "items": []})
        assert response.status_code == 400

    @pytest.mark.parametrize("quantity", [0, -5])
    def test_non_positive_quantity_rejected(self, client, quantity):
        response = client.post("/api/restock-orders", json={
            "budget": 1000,
            "items": [{"sku": "WDG-001", "quantity": quantity}],
        })
        assert response.status_code == 400

    def test_unknown_sku_returns_404(self, client):
        response = client.post("/api/restock-orders", json={
            "budget": 1000,
            "items": [{"sku": "NOPE-000", "quantity": 1}],
        })
        assert response.status_code == 404

    def test_client_supplied_price_is_ignored(self, client):
        """A tampered unit_cost must not let an order slip under the budget."""
        response = client.post("/api/restock-orders", json={
            "budget": 10,
            "items": [{"sku": "WDG-001", "quantity": 100, "unit_cost": 0.01}],
        })
        assert response.status_code == 400


class TestListRestockOrders:
    def test_empty_by_default(self, client):
        assert client.get("/api/restock-orders").json() == []

    def test_newest_first(self, client):
        for sku in ("GSK-203", "BRG-102"):
            client.post("/api/restock-orders", json={
                "budget": 100000,
                "items": [{"sku": sku, "quantity": 5}],
            })
        orders = client.get("/api/restock-orders").json()
        assert [o["items"][0]["sku"] for o in orders] == ["BRG-102", "GSK-203"]
