"""
Tests for restocking API endpoints (recommendations and submitted orders).
"""
import pytest

import main


@pytest.fixture(autouse=True)
def clear_submitted_orders():
    """Submitted orders live in a module-level list, so reset it around each test."""
    main.submitted_orders.clear()
    yield
    main.submitted_orders.clear()


class TestRestockRecommendations:
    """Test suite for the restock recommendation endpoint."""

    def test_recommendations_structure(self, client):
        """Test the response shape for a normal budget."""
        response = client.get("/api/restocking/recommendations?budget=2500")
        assert response.status_code == 200

        data = response.json()
        assert data["budget"] == 2500
        assert isinstance(data["items"], list)
        assert len(data["items"]) > 0
        for key in ("total_cost", "remaining_budget"):
            assert isinstance(data[key], (int, float))

        item = data["items"][0]
        for key in ("sku", "name", "quantity", "unit_cost", "line_total", "lead_time_days"):
            assert key in item

    def test_recommendations_only_increasing_trend(self, client):
        """Test that only items with rising demand are recommended."""
        forecasts = client.get("/api/demand").json()
        increasing = {f["item_sku"] for f in forecasts if f["trend"] == "increasing"}

        data = client.get("/api/restocking/recommendations?budget=100000").json()
        assert len(data["items"]) > 0
        for item in data["items"]:
            assert item["sku"] in increasing

    def test_recommendations_stay_within_budget(self, client):
        """Test that total cost never exceeds the budget and the totals add up."""
        for budget in (0, 100, 500, 2500, 6000, 100000):
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget
            assert abs(data["total_cost"] + data["remaining_budget"] - budget) < 0.01
            assert abs(sum(i["line_total"] for i in data["items"]) - data["total_cost"]) < 0.01

    def test_recommendations_zero_budget(self, client):
        """Test that a zero budget recommends nothing."""
        data = client.get("/api/restocking/recommendations?budget=0").json()
        assert data["items"] == []
        assert data["total_cost"] == 0

    def test_recommendations_negative_budget(self, client):
        """Test that a negative budget is rejected."""
        response = client.get("/api/restocking/recommendations?budget=-1")
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_recommendations_missing_budget(self, client):
        """Test that the budget parameter is required."""
        response = client.get("/api/restocking/recommendations")
        assert response.status_code == 422

    def test_recommendations_quantity_capped_at_demand_gap(self, client):
        """Test that no item is recommended beyond its forecast demand increase."""
        forecasts = {f["item_sku"]: f for f in client.get("/api/demand").json()}
        data = client.get("/api/restocking/recommendations?budget=1000000").json()

        for item in data["items"]:
            f = forecasts[item["sku"]]
            assert item["quantity"] == f["forecasted_demand"] - f["current_demand"]

    def test_larger_budget_never_buys_less(self, client):
        """Test that raising the budget never lowers the units recommended."""
        previous_units = -1
        for budget in (0, 250, 1000, 2500, 5000, 10000):
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            units = sum(i["quantity"] for i in data["items"])
            assert units >= previous_units
            previous_units = units


class TestRestockOrders:
    """Test suite for submitting and listing restocking orders."""

    def _first_two_skus(self, client):
        items = client.get("/api/restocking/recommendations?budget=100000").json()["items"]
        assert len(items) >= 2
        return items[0], items[1]

    def test_create_order(self, client):
        """Test submitting an order returns 201 with the expected shape."""
        a, _ = self._first_two_skus(client)
        response = client.post(
            "/api/restocking-orders",
            json={"items": [{"sku": a["sku"], "quantity": 5}]},
        )
        assert response.status_code == 201

        order = response.json()
        assert order["order_number"].startswith("RST-")
        assert order["status"] == "Processing"
        assert len(order["items"]) == 1
        assert order["items"][0]["quantity"] == 5
        assert abs(order["total_value"] - 5 * a["unit_cost"]) < 0.01
        assert "T" in order["order_date"]
        assert "T" in order["expected_delivery"]

    def test_lead_time_is_longest_item_lead_time(self, client):
        """Test that the order lead time is the max across its items."""
        a, b = self._first_two_skus(client)
        order = client.post(
            "/api/restocking-orders",
            json={"items": [{"sku": a["sku"], "quantity": 1}, {"sku": b["sku"], "quantity": 1}]},
        ).json()

        assert order["lead_time_days"] == max(a["lead_time_days"], b["lead_time_days"])

    def test_client_supplied_price_is_ignored(self, client):
        """Test that extra client fields such as price cannot change the order cost."""
        a, _ = self._first_two_skus(client)
        order = client.post(
            "/api/restocking-orders",
            json={"items": [{"sku": a["sku"], "quantity": 2, "unit_cost": 0.01, "line_total": 0.02}]},
        ).json()

        assert order["items"][0]["unit_cost"] == a["unit_cost"]
        assert abs(order["total_value"] - 2 * a["unit_cost"]) < 0.01

    def test_create_order_unknown_sku(self, client):
        """Test that an unknown SKU is rejected."""
        response = client.post(
            "/api/restocking-orders",
            json={"items": [{"sku": "NOPE-000", "quantity": 1}]},
        )
        assert response.status_code == 400
        assert "unknown sku" in response.json()["detail"].lower()

    def test_create_order_invalid_quantity(self, client):
        """Test that zero and negative quantities are rejected."""
        a, _ = self._first_two_skus(client)
        for quantity in (0, -3):
            response = client.post(
                "/api/restocking-orders",
                json={"items": [{"sku": a["sku"], "quantity": quantity}]},
            )
            assert response.status_code == 400

    def test_create_order_empty_items(self, client):
        """Test that an order with no items is rejected."""
        response = client.post("/api/restocking-orders", json={"items": []})
        assert response.status_code == 400

    def test_list_orders_empty(self, client):
        """Test that no orders are listed before any are submitted."""
        response = client.get("/api/restocking-orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_list_orders_newest_first(self, client):
        """Test that submitted orders are listed newest first with unique numbers."""
        a, _ = self._first_two_skus(client)
        first = client.post("/api/restocking-orders", json={"items": [{"sku": a["sku"], "quantity": 1}]}).json()
        second = client.post("/api/restocking-orders", json={"items": [{"sku": a["sku"], "quantity": 2}]}).json()

        listed = client.get("/api/restocking-orders").json()
        assert [o["id"] for o in listed] == [second["id"], first["id"]]
        assert first["order_number"] != second["order_number"]
