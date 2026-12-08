"""
Tests for restocking API endpoints.
"""
from datetime import datetime

import pytest

import restocking


def forecast(sku, current, forecasted, unit_cost, lead_time=5):
    return {
        "item_sku": sku, "item_name": sku, "current_demand": current,
        "forecasted_demand": forecasted, "unit_cost": unit_cost, "lead_time_days": lead_time,
    }


@pytest.fixture(autouse=True)
def orders_file(tmp_path, monkeypatch):
    """Keep tests from writing to the real data directory."""
    path = tmp_path / "restocking_orders.json"
    monkeypatch.setattr(restocking, "ORDERS_FILE", path)
    return path


class TestRecommendationLogic:
    def test_priority_is_relative_growth(self):
        lines = restocking.recommend(
            [forecast("SMALL", 1000, 1100, 1), forecast("FAST", 10, 15, 1)], 1000)
        assert [line["item_sku"] for line in lines] == ["FAST", "SMALL"]

    def test_non_growing_items_are_skipped(self):
        lines = restocking.recommend(
            [forecast("DOWN", 50, 35, 1), forecast("FLAT", 50, 50, 1)], 1000)
        assert lines == []

    def test_partial_fill_then_cheaper_item(self):
        lines = restocking.recommend(
            [forecast("A", 10, 20, 30), forecast("B", 100, 110, 5)], 100)
        assert [(line["item_sku"], line["quantity"]) for line in lines] == [("A", 3), ("B", 2)]

    def test_exact_budget_is_not_lost_to_float_rounding(self):
        lines = restocking.recommend([forecast("A", 1, 4, 0.1)], 0.3)
        assert lines[0]["quantity"] == 3


class TestRestockingEndpoints:
    @pytest.mark.parametrize("budget", [0, 100, 2500, 100000])
    def test_recommendations_stay_within_budget(self, client, budget):
        response = client.get(f"/api/restocking/recommendations?budget={budget}")
        assert response.status_code == 200
        data = response.json()
        assert data["total_cost"] <= budget
        assert data["total_cost"] <= data["max_budget"]

    @pytest.mark.parametrize("budget", ["-1", "inf", "nan", "abc", "1e308"])
    def test_invalid_budget(self, client, budget):
        response = client.get(f"/api/restocking/recommendations?budget={budget}")
        assert response.status_code == 422

    def test_negative_order_budget(self, client):
        assert client.post("/api/restocking/orders", json={"budget": -1}).status_code == 422

    def test_unaffordable_order_is_rejected(self, client, orders_file):
        response = client.post("/api/restocking/orders", json={"budget": 0})
        assert response.status_code == 400
        assert not orders_file.exists()

    def test_create_and_list_orders(self, client):
        first = client.post("/api/restocking/orders", json={"budget": 2000})
        second = client.post("/api/restocking/orders", json={"budget": 8000})
        assert first.status_code == second.status_code == 201

        listed = client.get("/api/restocking/orders").json()
        assert [o["order_number"] for o in listed] == ["RST-0002", "RST-0001"]
        assert listed[1] == first.json()
        assert listed[1]["status"] == "Submitted"

    def test_lead_time_is_slowest_line(self, client):
        order = client.post("/api/restocking/orders", json={"budget": 8000}).json()
        assert order["lead_time_days"] == max(i["lead_time_days"] for i in order["items"])
        delta = (datetime.fromisoformat(order["expected_delivery"])
                 - datetime.fromisoformat(order["order_date"]))
        assert delta.days == order["lead_time_days"]
