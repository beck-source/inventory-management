"""
Tests for restocking API endpoints.
"""
import json

import pytest

import main
import mock_data


@pytest.fixture(autouse=True)
def isolated_restocking_store(tmp_path, monkeypatch):
    """Redirect restocking persistence to a temp file and reset state per test."""
    store_file = tmp_path / "restocking_orders.json"
    monkeypatch.setattr(mock_data, "RESTOCKING_ORDERS_FILE", str(store_file))
    monkeypatch.setattr(main, "restocking_orders", [])
    yield store_file


class TestRestockingRecommendations:
    def test_zero_budget_recommends_nothing(self, client):
        response = client.get("/api/restocking/recommendations?budget=0")
        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total_cost"] == 0
        assert data["remaining_budget"] == 0

    def test_negative_budget_is_rejected(self, client):
        response = client.get("/api/restocking/recommendations?budget=-5")
        assert response.status_code == 400

    def test_largest_shortfall_is_ranked_first(self, client):
        response = client.get("/api/restocking/recommendations?budget=1000000")
        items = response.json()["items"]
        shortfalls = {
            f["item_sku"]: f["forecasted_demand"] - f["quantity_on_hand"]
            for f in mock_data.demand_forecasts
            if f["forecasted_demand"] > f["quantity_on_hand"]
        }
        expected_order = sorted(shortfalls, key=shortfalls.get, reverse=True)
        # With an unlimited budget every short item is fully funded, in rank order
        assert [i["sku"] for i in items] == expected_order
        assert [i["quantity"] for i in items] == [shortfalls[s] for s in expected_order]

    def test_quantities_never_exceed_shortfall(self, client):
        items = client.get("/api/restocking/recommendations?budget=1000000").json()["items"]
        forecasts = {f["item_sku"]: f for f in mock_data.demand_forecasts}
        for item in items:
            f = forecasts[item["sku"]]
            assert item["quantity"] <= f["forecasted_demand"] - f["quantity_on_hand"]

    def test_budget_is_never_exceeded(self, client):
        data = client.get("/api/restocking/recommendations?budget=500").json()
        assert data["total_cost"] <= 500
        assert data["remaining_budget"] == pytest.approx(500 - data["total_cost"])

    def test_last_item_can_be_partially_funded(self, client):
        data = client.get("/api/restocking/recommendations?budget=100").json()
        assert data["items"], "a small budget should buy something"
        assert all(item["quantity"] >= 1 for item in data["items"])
        assert data["total_cost"] <= 100

    def test_lead_time_is_longest_line_item(self, client):
        data = client.get("/api/restocking/recommendations?budget=1000000").json()
        assert data["lead_time_days"] == max(i["lead_time_days"] for i in data["items"])


class TestCreateRestockingOrder:
    def test_valid_order_is_recorded_and_persisted(self, client, isolated_restocking_store):
        response = client.post("/api/restocking/orders", json={
            "budget": 1000,
            "items": [{"sku": "WDG-001", "quantity": 10}],
        })
        assert response.status_code == 201
        order = response.json()
        assert order["total_cost"] == pytest.approx(249.9)
        assert order["status"] == "Submitted"
        assert order["expected_delivery"] > order["submitted_at"]
        saved = json.loads(isolated_restocking_store.read_text())
        assert [o["id"] for o in saved] == [order["id"]]

    def test_costs_are_recomputed_on_server(self, client):
        response = client.post("/api/restocking/orders", json={
            "budget": 1000,
            "items": [{"sku": "WDG-001", "quantity": 2}],
        })
        assert response.json()["items"][0]["unit_cost"] == 24.99

    def test_over_budget_is_rejected(self, client, isolated_restocking_store):
        response = client.post("/api/restocking/orders", json={
            "budget": 10,
            "items": [{"sku": "WDG-001", "quantity": 10}],
        })
        assert response.status_code == 400
        assert not isolated_restocking_store.exists()

    def test_empty_order_is_rejected(self, client):
        response = client.post("/api/restocking/orders", json={"budget": 100, "items": []})
        assert response.status_code == 400

    def test_unknown_sku_is_rejected(self, client):
        response = client.post("/api/restocking/orders", json={
            "budget": 100,
            "items": [{"sku": "NOPE-999", "quantity": 1}],
        })
        assert response.status_code == 400

    def test_non_positive_quantity_is_rejected(self, client):
        response = client.post("/api/restocking/orders", json={
            "budget": 100,
            "items": [{"sku": "WDG-001", "quantity": 0}],
        })
        assert response.status_code == 400


class TestListRestockingOrders:
    def test_empty_list_initially(self, client):
        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_newest_order_first(self, client):
        for quantity in (1, 2):
            client.post("/api/restocking/orders", json={
                "budget": 1000,
                "items": [{"sku": "WDG-001", "quantity": quantity}],
            })
        orders = client.get("/api/restocking/orders").json()
        assert [o["id"] for o in orders] == ["RO-0002", "RO-0001"]
