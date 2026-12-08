"""Tests for the restocking recommendation and order endpoints."""

import pytest

from mock_data import submitted_orders, inventory_items


@pytest.fixture(autouse=True)
def restore_submitted_orders():
    # main.py holds a reference to the same list object as mock_data, so restore
    # the contents in place. Rebinding the name would not reach main.py.
    backup = list(submitted_orders)
    yield
    submitted_orders[:] = backup


def _cheapest_short_sku(client):
    """Return (sku, unit_cost) for a recommended item, to build a valid order."""
    rec = client.get("/api/restocking/recommendations?budget=100000").json()
    item = min(rec["items"], key=lambda i: i["unit_cost"])
    return item["sku"], item["unit_cost"]


class TestRestockRecommendations:

    def test_zero_budget_returns_no_items(self, client):
        response = client.get("/api/restocking/recommendations?budget=0")
        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total_cost"] == 0

    def test_total_never_exceeds_budget(self, client):
        for budget in [50, 500, 2500, 10000]:
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget
            assert data["remaining_budget"] >= 0
            assert data["total_cost"] + data["remaining_budget"] == pytest.approx(budget)

    def test_larger_budget_never_buys_less(self, client):
        small = client.get("/api/restocking/recommendations?budget=1000").json()
        large = client.get("/api/restocking/recommendations?budget=5000").json()
        assert large["total_cost"] >= small["total_cost"]

    def test_quantities_never_exceed_shortfall(self, client):
        data = client.get("/api/restocking/recommendations?budget=100000").json()
        for item in data["items"]:
            assert 0 < item["recommended_quantity"] <= item["shortfall"]
            assert item["shortfall"] == item["forecasted_demand"] - item["quantity_on_hand"]

    def test_items_ordered_by_trend_then_shortfall(self, client):
        data = client.get("/api/restocking/recommendations?budget=100000").json()
        priority = {"increasing": 0, "stable": 1, "decreasing": 2}
        keys = [(priority[i["trend"]], -i["shortfall"]) for i in data["items"]]
        assert keys == sorted(keys)

    def test_stock_above_forecast_is_not_recommended(self, client):
        # MTR-304 has 40 on hand against a forecast of 35, so it has no shortfall.
        data = client.get("/api/restocking/recommendations?budget=100000").json()
        assert "MTR-304" not in [i["sku"] for i in data["items"]]

    def test_full_restock_cost_is_present_and_positive(self, client):
        data = client.get("/api/restocking/recommendations?budget=0").json()
        assert data["full_restock_cost"] > 0

    def test_budget_at_full_cost_recommends_every_shortfall(self, client):
        full = client.get("/api/restocking/recommendations?budget=0").json()["full_restock_cost"]
        data = client.get(f"/api/restocking/recommendations?budget={full}").json()
        for item in data["items"]:
            assert item["recommended_quantity"] == item["shortfall"]

    def test_lead_time_comes_from_category(self, client):
        data = client.get("/api/restocking/recommendations?budget=100000").json()
        for item in data["items"]:
            assert item["lead_time_days"] > 0

    def test_negative_budget_rejected(self, client):
        response = client.get("/api/restocking/recommendations?budget=-1")
        assert response.status_code == 422

    def test_missing_budget_rejected(self, client):
        response = client.get("/api/restocking/recommendations")
        assert response.status_code == 422


class TestSubmitRestockingOrder:

    def test_submit_returns_201_with_lead_time_and_delivery(self, client):
        sku, unit_cost = _cheapest_short_sku(client)
        response = client.post("/api/restocking/orders", json={
            "budget": unit_cost * 2,
            "items": [{"sku": sku, "quantity": 2}],
        })
        assert response.status_code == 201
        order = response.json()
        assert order["status"] == "Submitted"
        assert order["total_cost"] == pytest.approx(unit_cost * 2)
        assert order["lead_time_days"] == max(i["lead_time_days"] for i in order["items"])
        assert order["expected_delivery"] > order["submitted_date"]

    def test_server_uses_its_own_unit_cost(self, client):
        # The client does not send prices. The total must come from inventory.
        sku, unit_cost = _cheapest_short_sku(client)
        response = client.post("/api/restocking/orders", json={
            "budget": 100000,
            "items": [{"sku": sku, "quantity": 1}],
        })
        assert response.json()["items"][0]["unit_cost"] == unit_cost

    def test_new_order_listed_first(self, client):
        sku, _ = _cheapest_short_sku(client)
        created = client.post("/api/restocking/orders", json={
            "budget": 100000,
            "items": [{"sku": sku, "quantity": 1}],
        }).json()
        listed = client.get("/api/restocking/orders").json()
        assert listed[0]["id"] == created["id"]

    def test_unknown_sku_returns_404(self, client):
        response = client.post("/api/restocking/orders", json={
            "budget": 1000,
            "items": [{"sku": "NOPE-999", "quantity": 1}],
        })
        assert response.status_code == 404

    def test_over_budget_returns_400(self, client):
        sku, _ = _cheapest_short_sku(client)
        response = client.post("/api/restocking/orders", json={
            "budget": 0.01,
            "items": [{"sku": sku, "quantity": 1000}],
        })
        assert response.status_code == 400

    def test_empty_items_returns_400(self, client):
        response = client.post("/api/restocking/orders", json={"budget": 1000, "items": []})
        assert response.status_code == 400

    def test_zero_quantity_returns_422(self, client):
        sku, _ = _cheapest_short_sku(client)
        response = client.post("/api/restocking/orders", json={
            "budget": 1000,
            "items": [{"sku": sku, "quantity": 0}],
        })
        assert response.status_code == 422

    def test_duplicate_sku_returns_400(self, client):
        sku, _ = _cheapest_short_sku(client)
        response = client.post("/api/restocking/orders", json={
            "budget": 100000,
            "items": [{"sku": sku, "quantity": 1}, {"sku": sku, "quantity": 1}],
        })
        assert response.status_code == 400

    def test_does_not_change_main_orders_list(self, client):
        before = len(client.get("/api/orders").json())
        sku, _ = _cheapest_short_sku(client)
        client.post("/api/restocking/orders", json={
            "budget": 100000,
            "items": [{"sku": sku, "quantity": 1}],
        })
        assert len(client.get("/api/orders").json()) == before

    def test_does_not_change_inventory(self, client):
        sku, _ = _cheapest_short_sku(client)
        before = next(i["quantity_on_hand"] for i in inventory_items if i["sku"] == sku)
        client.post("/api/restocking/orders", json={
            "budget": 100000,
            "items": [{"sku": sku, "quantity": 1}],
        })
        after = next(i["quantity_on_hand"] for i in inventory_items if i["sku"] == sku)
        assert before == after
