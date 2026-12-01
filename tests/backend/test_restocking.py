"""
Tests for the restocking endpoints: budget-based recommendations and order submission.
"""
from datetime import date, timedelta

import pytest

import main

RECS = "/api/restocking/recommendations"
ORDERS = "/api/restocking/orders"


@pytest.fixture(autouse=True)
def clear_submitted_orders():
    """Orders live in module memory; reset them so tests stay independent."""
    main.submitted_orders.clear()
    yield
    main.submitted_orders.clear()


def get_max_budget(client):
    return client.get(f"{RECS}?budget=0").json()["max_budget"]


class TestRestockingRecommendations:
    def test_structure_and_types(self, client):
        response = client.get(f"{RECS}?budget=5000")
        assert response.status_code == 200
        data = response.json()
        for field in ["budget", "max_budget", "total_cost", "remaining_budget", "recommendations", "skipped"]:
            assert field in data, f"Missing field: {field}"
        assert isinstance(data["recommendations"], list)
        assert len(data["recommendations"]) > 0
        rec = data["recommendations"][0]
        for field in ["sku", "name", "category", "warehouse", "quantity_on_hand", "forecasted_demand",
                      "trend", "shortfall", "recommended_quantity", "unit_cost", "line_cost", "lead_time_days"]:
            assert field in rec, f"Missing field: {field}"

    def test_spend_never_exceeds_budget(self, client):
        for budget in [100, 1000, 5000, 20000]:
            data = client.get(f"{RECS}?budget={budget}").json()
            assert data["total_cost"] <= budget + 0.01
            assert abs(data["remaining_budget"] - (budget - data["total_cost"])) < 0.01

    def test_total_cost_matches_line_costs(self, client):
        data = client.get(f"{RECS}?budget=8000").json()
        assert abs(data["total_cost"] - sum(r["line_cost"] for r in data["recommendations"])) < 0.01
        for rec in data["recommendations"]:
            assert abs(rec["line_cost"] - rec["recommended_quantity"] * rec["unit_cost"]) < 0.01
            assert 0 < rec["recommended_quantity"] <= rec["shortfall"]

    def test_zero_budget_recommends_nothing(self, client):
        data = client.get(f"{RECS}?budget=0").json()
        assert data["recommendations"] == []
        assert data["total_cost"] == 0
        assert len(data["skipped"]) > 0
        assert data["max_budget"] > 0

    def test_max_budget_funds_every_shortfall(self, client):
        max_budget = get_max_budget(client)
        data = client.get(f"{RECS}?budget={max_budget}").json()
        assert data["skipped"] == []
        assert all(r["recommended_quantity"] == r["shortfall"] for r in data["recommendations"])
        assert abs(data["total_cost"] - max_budget) < 0.01

    def test_most_urgent_items_come_first(self, client):
        data = client.get(f"{RECS}?budget={get_max_budget(client)}").json()
        coverage = [r["quantity_on_hand"] / r["forecasted_demand"] for r in data["recommendations"]]
        assert coverage == sorted(coverage)

    def test_only_forecasted_skus_are_recommended(self, client):
        forecast_skus = {f["item_sku"] for f in client.get("/api/demand").json()}
        data = client.get(f"{RECS}?budget={get_max_budget(client)}").json()
        assert {r["sku"] for r in data["recommendations"]} <= forecast_skus

    def test_values_match_inventory_endpoint(self, client):
        inventory = {i["sku"]: i for i in client.get("/api/inventory").json()}
        data = client.get(f"{RECS}?budget={get_max_budget(client)}").json()
        for rec in data["recommendations"]:
            assert rec["unit_cost"] == inventory[rec["sku"]]["unit_cost"]
            assert rec["quantity_on_hand"] == inventory[rec["sku"]]["quantity_on_hand"]

    def test_warehouse_filter(self, client):
        data = client.get(f"{RECS}?budget=50000&warehouse=London").json()
        assert len(data["recommendations"]) > 0
        assert all(r["warehouse"] == "London" for r in data["recommendations"] + data["skipped"])

    def test_category_filter_is_case_insensitive(self, client):
        data = client.get(f"{RECS}?budget=50000&category=actuators").json()
        assert len(data["recommendations"]) > 0
        assert all(r["category"] == "Actuators" for r in data["recommendations"] + data["skipped"])

    def test_combined_filters(self, client):
        data = client.get(f"{RECS}?budget=50000&warehouse=San Francisco&category=Actuators").json()
        for r in data["recommendations"] + data["skipped"]:
            assert r["warehouse"] == "San Francisco"
            assert r["category"] == "Actuators"

    def test_all_filter_value_means_no_filter(self, client):
        assert client.get(f"{RECS}?budget=3000&warehouse=all&category=all").json() == \
            client.get(f"{RECS}?budget=3000").json()

    def test_lead_time_follows_category(self, client):
        data = client.get(f"{RECS}?budget={get_max_budget(client)}").json()
        expected = {c.title(): d for c, d in main.LEAD_TIME_DAYS_BY_CATEGORY.items()}
        for rec in data["recommendations"]:
            assert rec["lead_time_days"] == expected[rec["category"]]

    def test_negative_budget_returns_400(self, client):
        response = client.get(f"{RECS}?budget=-1")
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_missing_budget_returns_422(self, client):
        assert client.get(RECS).status_code == 422

    def test_does_not_mutate_inventory(self, client):
        before = client.get("/api/inventory").json()
        client.get(f"{RECS}?budget=10000")
        assert client.get("/api/inventory").json() == before


class TestRestockingOrders:
    def test_place_order_returns_201(self, client):
        response = client.post(ORDERS, json={"budget": 5000})
        assert response.status_code == 201
        order = response.json()
        for field in ["id", "created_at", "items", "total_cost", "lead_time_days",
                      "expected_delivery_date", "status"]:
            assert field in order, f"Missing field: {field}"
        assert order["id"].startswith("RST-")
        assert order["status"] == "Submitted"

    def test_order_matches_recommendations(self, client):
        plan = client.get(f"{RECS}?budget=5000").json()
        order = client.post(ORDERS, json={"budget": 5000}).json()
        assert order["items"] == plan["recommendations"]
        assert abs(order["total_cost"] - plan["total_cost"]) < 0.01

    def test_lead_time_is_slowest_item_and_sets_delivery_date(self, client):
        order = client.post(ORDERS, json={"budget": get_max_budget(client)}).json()
        assert order["lead_time_days"] == max(i["lead_time_days"] for i in order["items"])
        expected = date.today() + timedelta(days=order["lead_time_days"])
        assert order["expected_delivery_date"] == expected.isoformat()

    def test_order_respects_filters(self, client):
        order = client.post(ORDERS, json={"budget": 50000, "warehouse": "Tokyo"}).json()
        assert len(order["items"]) > 0
        assert all(i["warehouse"] == "Tokyo" for i in order["items"])

    def test_client_prices_are_ignored(self, client):
        plan = client.get(f"{RECS}?budget=5000").json()
        order = client.post(ORDERS, json={"budget": 5000, "total_cost": 1, "items": []}).json()
        assert abs(order["total_cost"] - plan["total_cost"]) < 0.01

    def test_zero_budget_returns_400(self, client):
        assert client.post(ORDERS, json={"budget": 0}).status_code == 400

    def test_negative_budget_returns_400(self, client):
        assert client.post(ORDERS, json={"budget": -50}).status_code == 400

    def test_budget_too_small_for_any_item_returns_400(self, client):
        response = client.post(ORDERS, json={"budget": 0.01})
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_missing_budget_returns_422(self, client):
        assert client.post(ORDERS, json={}).status_code == 422

    def test_submitted_orders_listed_newest_first(self, client):
        assert client.get(ORDERS).json() == []
        first = client.post(ORDERS, json={"budget": 3000}).json()
        second = client.post(ORDERS, json={"budget": 6000}).json()
        listed = client.get(ORDERS).json()
        assert [o["id"] for o in listed] == [second["id"], first["id"]]
        assert first["id"] != second["id"]


class TestRestockingEdgeCases:
    def test_nan_and_infinite_budget_return_400(self, client):
        for bad in ["nan", "inf", "-inf"]:
            assert client.get(f"{RECS}?budget={bad}").status_code == 400

    def test_infinite_budget_in_order_returns_400(self, client):
        response = client.post(ORDERS, content='{"budget": Infinity}',
                               headers={"Content-Type": "application/json"})
        assert response.status_code in (400, 422)

    def test_budget_exactly_matching_unit_cost_buys_one_unit(self, client):
        # Cent-exact budgets must not lose a unit to float drift
        data = client.get(f"{RECS}?budget=6.40&category=power supplies&warehouse=Tokyo").json()
        gasket = [r for r in data["recommendations"] if r["sku"] == "GSK-203"]
        assert gasket and gasket[0]["recommended_quantity"] == 1
