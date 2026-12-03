"""
Tests for restocking API endpoints.
"""
import pytest


def _recommend(client, budget):
    response = client.get("/api/restocking/recommendations", params={"budget": budget})
    assert response.status_code == 200
    return response.json()


class TestRestockingRecommendations:
    """Test suite for GET /api/restocking/recommendations."""

    def test_recommendations_structure(self, client):
        """Test that the response has the expected top-level and item fields."""
        data = _recommend(client, 10000)

        for key in ("budget", "total_cost", "remaining_budget", "lead_time_days", "recommendations"):
            assert key in data
        assert isinstance(data["recommendations"], list)

        for item in data["recommendations"]:
            for key in ("sku", "name", "trend", "forecasted_demand", "on_hand", "quantity", "unit_cost", "line_cost"):
                assert key in item

    def test_total_never_exceeds_budget(self, client):
        """Test that the selected lines fit within the budget."""
        for budget in (0, 100, 1000, 10000, 100000):
            data = _recommend(client, budget)
            assert data["total_cost"] <= budget + 0.01
            assert abs(data["total_cost"] + data["remaining_budget"] - budget) < 0.01

    def test_line_cost_matches_quantity_times_unit_cost(self, client):
        """Test that each line's cost is quantity times unit cost."""
        data = _recommend(client, 100000)
        for item in data["recommendations"]:
            assert abs(item["line_cost"] - item["quantity"] * item["unit_cost"]) < 0.01

    def test_quantity_is_forecast_minus_on_hand(self, client):
        """Test that quantity is forecast demand minus stock on hand, never negative."""
        data = _recommend(client, 100000)
        for item in data["recommendations"]:
            assert item["quantity"] > 0
            assert item["quantity"] == max(0, item["forecasted_demand"] - item["on_hand"])

    def test_zero_budget_returns_nothing(self, client):
        """Test that a zero budget selects no items."""
        data = _recommend(client, 0)
        assert data["recommendations"] == []
        assert data["total_cost"] == 0

    def test_unpriced_skus_are_excluded(self, client):
        """SNR-420 and CTL-330 have no price in any source, so they must never be recommended."""
        data = _recommend(client, 1000000)
        skus = {item["sku"] for item in data["recommendations"]}
        assert "SNR-420" not in skus
        assert "CTL-330" not in skus

    def test_increasing_items_come_before_stable(self, client):
        """Test that urgent (increasing) items are selected before stable ones."""
        data = _recommend(client, 1000000)
        trends = [item["trend"] for item in data["recommendations"]]
        priority = {"increasing": 0, "stable": 1, "decreasing": 2}
        ranks = [priority[t] for t in trends]
        assert ranks == sorted(ranks)

    def test_lead_time_is_positive(self, client):
        """Test that lead time comes from the historical average."""
        data = _recommend(client, 1000)
        assert 6 <= data["lead_time_days"] <= 14

    def test_negative_budget_rejected(self, client):
        """Test that a negative budget fails validation."""
        response = client.get("/api/restocking/recommendations", params={"budget": -1})
        assert response.status_code == 422


class TestRestockingOrders:
    """Test suite for POST and GET /api/restocking/orders."""

    def _first_recommendation(self, client):
        data = _recommend(client, 1000000)
        assert data["recommendations"], "need at least one recommendation to place an order"
        return data["recommendations"][0]

    def test_create_order_succeeds(self, client):
        """Test submitting a valid order returns 201 with a Submitted status."""
        rec = self._first_recommendation(client)
        response = client.post("/api/restocking/orders", json={
            "budget": rec["line_cost"],
            "items": [{"sku": rec["sku"], "name": rec["name"], "quantity": rec["quantity"], "unit_cost": rec["unit_cost"]}],
        })
        assert response.status_code == 201

        order = response.json()
        assert order["status"] == "Submitted"
        assert order["order_number"].startswith("RST-")
        assert abs(order["total_value"] - rec["line_cost"]) < 0.01
        assert "expected_delivery" in order
        assert "lead_time_days" in order

    def test_server_ignores_client_unit_cost(self, client):
        """Test that the server recomputes unit cost instead of trusting the client."""
        rec = self._first_recommendation(client)
        response = client.post("/api/restocking/orders", json={
            "budget": 1000000,
            "items": [{"sku": rec["sku"], "name": rec["name"], "quantity": 1, "unit_cost": 0.01}],
        })
        assert response.status_code == 201
        assert response.json()["items"][0]["unit_cost"] == rec["unit_cost"]

    def test_order_over_budget_rejected(self, client):
        """Test that an order whose total exceeds the budget returns 400."""
        rec = self._first_recommendation(client)
        response = client.post("/api/restocking/orders", json={
            "budget": 0.01,
            "items": [{"sku": rec["sku"], "name": rec["name"], "quantity": rec["quantity"], "unit_cost": rec["unit_cost"]}],
        })
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()

    def test_empty_order_rejected(self, client):
        """Test that an order with no items returns 400."""
        response = client.post("/api/restocking/orders", json={"budget": 100, "items": []})
        assert response.status_code == 400

    def test_zero_quantity_rejected(self, client):
        """Test that a line with zero quantity returns 400."""
        rec = self._first_recommendation(client)
        response = client.post("/api/restocking/orders", json={
            "budget": 100,
            "items": [{"sku": rec["sku"], "name": rec["name"], "quantity": 0, "unit_cost": rec["unit_cost"]}],
        })
        assert response.status_code == 400

    def test_unpriced_sku_rejected(self, client):
        """Test that a SKU with no price on record cannot be ordered."""
        response = client.post("/api/restocking/orders", json={
            "budget": 100000,
            "items": [{"sku": "SNR-420", "name": "Sensor", "quantity": 1, "unit_cost": 1}],
        })
        assert response.status_code == 400

    def test_submitted_order_listed_newest_first(self, client):
        """Test that a submitted order appears at the top of the list."""
        rec = self._first_recommendation(client)
        created = client.post("/api/restocking/orders", json={
            "budget": rec["line_cost"],
            "items": [{"sku": rec["sku"], "name": rec["name"], "quantity": rec["quantity"], "unit_cost": rec["unit_cost"]}],
        }).json()

        listed = client.get("/api/restocking/orders")
        assert listed.status_code == 200
        assert listed.json()[0]["order_number"] == created["order_number"]
