"""
Tests for restocking API endpoints.

The restock order list is in-memory and shared across the test session, so
order tests assert on the orders they create rather than on total counts.
"""
import json
from datetime import datetime
from pathlib import Path

import pytest


DATA_DIR = Path(__file__).parent.parent.parent / "server" / "data"


def _load(name):
    with open(DATA_DIR / name, encoding="utf-8") as f:
        return json.load(f)


class TestRestockRecommendations:
    """Test suite for GET /api/restock/recommendations."""

    def test_budget_zero_recommends_nothing(self, client):
        """A zero budget cannot buy anything."""
        response = client.get("/api/restock/recommendations?budget=0")
        assert response.status_code == 200

        data = response.json()
        assert data["items"] == []
        assert data["spent"] == 0
        assert data["remaining"] == 0

    def test_negative_budget_rejected(self, client):
        """Budget must be non-negative."""
        response = client.get("/api/restock/recommendations?budget=-1")
        assert response.status_code == 422

    def test_missing_budget_rejected(self, client):
        """Budget is a required query parameter."""
        response = client.get("/api/restock/recommendations")
        assert response.status_code == 422

    @pytest.mark.parametrize("budget", [500, 1000, 5000, 50000, 1000000])
    def test_spend_never_exceeds_budget(self, client, budget):
        """Allocated spend must stay within the budget at every level."""
        data = client.get(f"/api/restock/recommendations?budget={budget}").json()

        assert data["spent"] <= budget
        assert data["remaining"] == pytest.approx(budget - data["spent"], abs=0.01)

        line_total = sum(item["line_cost"] for item in data["items"])
        assert data["spent"] == pytest.approx(line_total, abs=0.01)

    def test_line_cost_matches_quantity_times_unit_cost(self, client):
        """Each line cost must equal quantity times unit cost."""
        data = client.get("/api/restock/recommendations?budget=1000000").json()
        assert data["items"], "expected recommendations for a large budget"

        for item in data["items"]:
            assert item["quantity"] > 0
            assert item["quantity"] <= item["forecast_gap"]
            assert item["line_cost"] == pytest.approx(item["quantity"] * item["unit_cost"], abs=0.01)

    def test_items_ranked_by_gap_cost_descending(self, client):
        """Items are ordered by the cost of their full forecast gap, largest first."""
        data = client.get("/api/restock/recommendations?budget=1000000").json()
        gap_costs = [item["forecast_gap"] * item["unit_cost"] for item in data["items"]]
        assert gap_costs == sorted(gap_costs, reverse=True)

    def test_forecast_only_sku_uses_zero_stock(self, client):
        """A forecast SKU with no inventory row counts as zero stock, so its whole forecast is the gap."""
        data = client.get("/api/restock/recommendations?budget=1000000").json()
        by_sku = {item["sku"]: item for item in data["items"]}

        # WDG-001 has a forecast and a unit cost but no inventory row.
        assert "WDG-001" in by_sku
        wdg = by_sku["WDG-001"]
        assert wdg["stock_on_hand"] == 0
        assert wdg["forecast_gap"] == wdg["forecasted_demand"]

    def test_sku_without_known_cost_excluded(self, client):
        """SKUs with no unit cost cannot be budgeted and must not be recommended."""
        data = client.get("/api/restock/recommendations?budget=1000000").json()
        recommended = {item["sku"] for item in data["items"]}

        # SNR-420 and CTL-330 have a null unit_cost in demand_forecasts.json.
        assert "SNR-420" not in recommended
        assert "CTL-330" not in recommended

    def test_full_need_cost_matches_source_data(self, client):
        """full_need_cost is the cost to cover every priced gap, independent of budget."""
        forecasts = _load("demand_forecasts.json")
        inventory = _load("inventory.json")

        stock = {}
        for row in inventory:
            stock[row["sku"]] = stock.get(row["sku"], 0) + row["quantity_on_hand"]
        cost = {}
        for row in inventory:
            cost.setdefault(row["sku"], row["unit_cost"])
        for fc in forecasts:
            if fc.get("unit_cost") is not None:
                cost.setdefault(fc["item_sku"], fc["unit_cost"])

        expected = 0.0
        for fc in forecasts:
            sku = fc["item_sku"]
            if sku not in cost:
                continue
            gap = max(0, fc["forecasted_demand"] - stock.get(sku, 0))
            expected += gap * cost[sku]

        small = client.get("/api/restock/recommendations?budget=0").json()
        large = client.get("/api/restock/recommendations?budget=1000000").json()
        assert small["full_need_cost"] == pytest.approx(expected, abs=0.01)
        assert large["full_need_cost"] == pytest.approx(expected, abs=0.01)

    def test_partial_fill_buys_only_what_fits(self, client):
        """When an item's full gap does not fit, the quantity is the most units the remaining budget buys."""
        budget = 1000
        data = client.get(f"/api/restock/recommendations?budget={budget}").json()

        spent_before = 0.0
        partial_found = False
        for item in data["items"]:
            remaining_before = budget - spent_before
            if item["quantity"] < item["forecast_gap"]:
                partial_found = True
                # The quantity is the most units that fit, so one more unit would not fit.
                assert remaining_before - item["line_cost"] < item["unit_cost"]
            spent_before += item["line_cost"]

        assert partial_found, "expected at least one partially filled item at a budget of 1000"


class TestRestockOrders:
    """Test suite for POST and GET /api/restock/orders."""

    def test_create_order_returns_201_and_server_priced_total(self, client):
        """A valid order is created with prices computed on the server."""
        payload = {"items": [{"sku": "VLV-506", "quantity": 3}, {"sku": "WDG-001", "quantity": 2}]}
        response = client.post("/api/restock/orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["order_number"].startswith("RST-")
        assert order["status"] == "Submitted"
        assert order["lead_time_days"] == 14

        expected_total = round(3 * 156.0 + 2 * 24.99, 2)
        assert order["total_value"] == pytest.approx(expected_total, abs=0.01)

        by_sku = {line["sku"]: line for line in order["items"]}
        assert by_sku["VLV-506"]["unit_cost"] == 156.0
        assert by_sku["VLV-506"]["line_total"] == pytest.approx(468.0, abs=0.01)

    def test_client_supplied_unit_cost_is_ignored(self, client):
        """Extra price fields from the client must not affect the server-computed total."""
        payload = {"items": [{"sku": "VLV-506", "quantity": 1, "unit_cost": 0.01}]}
        response = client.post("/api/restock/orders", json=payload)
        assert response.status_code == 201
        assert response.json()["total_value"] == pytest.approx(156.0, abs=0.01)

    def test_expected_delivery_is_order_date_plus_lead_time(self, client):
        """Expected delivery equals the order date plus the fixed lead time."""
        payload = {"items": [{"sku": "GSK-203", "quantity": 1}]}
        order = client.post("/api/restock/orders", json=payload).json()

        ordered = datetime.fromisoformat(order["order_date"])
        expected = datetime.fromisoformat(order["expected_delivery"])
        assert (expected - ordered).days == order["lead_time_days"] == 14

    def test_unknown_sku_rejected(self, client):
        """An SKU with no known cost cannot be ordered."""
        payload = {"items": [{"sku": "NOPE-999", "quantity": 1}]}
        response = client.post("/api/restock/orders", json=payload)
        assert response.status_code == 400
        assert "NOPE-999" in response.json()["detail"]

    @pytest.mark.parametrize("payload", [
        {"items": []},
        {"items": [{"sku": "VLV-506", "quantity": 0}]},
        {"items": [{"sku": "VLV-506", "quantity": -2}]},
        {},
    ])
    def test_invalid_payload_rejected(self, client, payload):
        """Empty orders, zero or negative quantities, and missing items are validation errors."""
        response = client.post("/api/restock/orders", json=payload)
        assert response.status_code == 422

    def test_created_order_appears_in_list(self, client):
        """An order placed through POST is returned by GET."""
        created = client.post(
            "/api/restock/orders",
            json={"items": [{"sku": "MTR-304", "quantity": 1}]},
        ).json()

        orders = client.get("/api/restock/orders").json()
        assert isinstance(orders, list)
        assert any(o["order_number"] == created["order_number"] for o in orders)

    def test_restock_orders_response_structure(self, client):
        """Each restock order has the fields the Orders tab relies on."""
        client.post("/api/restock/orders", json={"items": [{"sku": "MTR-304", "quantity": 1}]})

        for order in client.get("/api/restock/orders").json():
            for field in ["id", "order_number", "items", "total_value", "status",
                          "order_date", "lead_time_days", "expected_delivery"]:
                assert field in order
            for line in order["items"]:
                for field in ["sku", "name", "quantity", "unit_cost", "line_total"]:
                    assert field in line
