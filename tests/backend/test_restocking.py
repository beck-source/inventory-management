"""
Tests for restocking API endpoints.
"""
import pytest


class TestRestockRecommendations:
    """Test suite for the restocking recommendations endpoint."""

    def test_get_recommendations(self, client):
        """Test getting recommendations with a generous budget."""
        response = client.get("/api/restocking/recommendations?budget=50000")
        assert response.status_code == 200

        data = response.json()
        assert len(data["items"]) > 0
        for field in ["budget", "items", "total_cost", "remaining_budget"]:
            assert field in data

        first = data["items"][0]
        for field in ["sku", "name", "category", "trend", "shortfall", "quantity",
                      "unit_cost", "line_total", "lead_time_days"]:
            assert field in first

    def test_recommendations_respect_budget(self, client):
        """Test that the total cost never exceeds the budget."""
        for budget in [0, 100, 1000, 5000, 20000, 100000]:
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget + 0.01
            assert abs(data["total_cost"] + data["remaining_budget"] - budget) < 0.01

    def test_zero_budget_returns_no_items(self, client):
        """Test that a zero budget recommends nothing."""
        data = client.get("/api/restocking/recommendations?budget=0").json()
        assert data["items"] == []
        assert data["total_cost"] == 0

    def test_negative_budget_rejected(self, client):
        """Test that a negative budget returns 400."""
        response = client.get("/api/restocking/recommendations?budget=-10")
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_quantity_never_exceeds_shortfall(self, client):
        """Test that recommended quantities are positive and capped by the shortfall."""
        data = client.get("/api/restocking/recommendations?budget=100000").json()
        for item in data["items"]:
            assert 0 < item["quantity"] <= item["shortfall"]
            assert abs(item["line_total"] - item["quantity"] * item["unit_cost"]) < 0.01

    def test_increasing_trend_items_come_first(self, client):
        """Test that urgency ordering puts increasing-trend items before others."""
        data = client.get("/api/restocking/recommendations?budget=100000").json()
        trends = [item["trend"] for item in data["items"]]
        rank = {"increasing": 0, "stable": 1, "decreasing": 2}
        ranks = [rank[t] for t in trends]
        assert ranks == sorted(ranks)

    def test_recommended_skus_exist_in_inventory(self, client):
        """Test that every recommended SKU matches an inventory item."""
        inventory_skus = {i["sku"] for i in client.get("/api/inventory").json()}
        data = client.get("/api/restocking/recommendations?budget=100000").json()
        for item in data["items"]:
            assert item["sku"] in inventory_skus


class TestPlaceRestockOrder:
    """Test suite for placing and listing restocking orders."""

    def _payload(self, client, budget=100000):
        recs = client.get(f"/api/restocking/recommendations?budget={budget}").json()
        return {
            "budget": budget,
            "items": [{"sku": i["sku"], "quantity": i["quantity"]} for i in recs["items"]],
        }, recs

    def test_place_order(self, client):
        """Test placing a valid order."""
        payload, recs = self._payload(client)
        before = len(client.get("/api/restocking/orders").json())

        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["order_number"].startswith("RST-")
        assert order["status"] == "Submitted"
        assert abs(order["total_value"] - recs["total_cost"]) < 0.01
        assert len(order["items"]) == len(payload["items"])

        after = client.get("/api/restocking/orders").json()
        assert len(after) == before + 1

    def test_lead_time_is_slowest_item(self, client):
        """Test that the order lead time is the maximum of its items' lead times."""
        payload, recs = self._payload(client)
        expected = max(i["lead_time_days"] for i in recs["items"])

        order = client.post("/api/restocking/orders", json=payload).json()
        assert order["lead_time_days"] == expected
        assert order["expected_delivery"] > order["submitted_at"]

    def test_submitted_order_not_in_customer_orders(self, client):
        """Test that restock orders do not leak into /api/orders or the dashboard."""
        before_orders = len(client.get("/api/orders").json())
        before_pending = client.get("/api/dashboard/summary").json()["pending_orders"]

        payload, _ = self._payload(client)
        client.post("/api/restocking/orders", json=payload)

        assert len(client.get("/api/orders").json()) == before_orders
        assert client.get("/api/dashboard/summary").json()["pending_orders"] == before_pending

    def test_unknown_sku_returns_404(self, client):
        """Test that an unknown SKU returns 404."""
        response = client.post("/api/restocking/orders", json={
            "budget": 1000, "items": [{"sku": "NOPE-999", "quantity": 1}]
        })
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_order_over_budget_returns_400(self, client):
        """Test that an order exceeding the budget is rejected."""
        payload, _ = self._payload(client)
        payload["budget"] = 1
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()

    @pytest.mark.parametrize("quantity", [0, -5])
    def test_non_positive_quantity_returns_400(self, client, quantity):
        """Test that zero or negative quantities are rejected."""
        sku = client.get("/api/inventory").json()[0]["sku"]
        response = client.post("/api/restocking/orders", json={
            "budget": 100000, "items": [{"sku": sku, "quantity": quantity}]
        })
        assert response.status_code == 400

    def test_empty_order_returns_400(self, client):
        """Test that an order with no items is rejected."""
        response = client.post("/api/restocking/orders", json={"budget": 1000, "items": []})
        assert response.status_code == 400

    def test_malformed_body_returns_422(self, client):
        """Test that a malformed body fails Pydantic validation."""
        response = client.post("/api/restocking/orders", json={"items": "bad"})
        assert response.status_code == 422

    def test_server_prices_ignore_client_values(self, client):
        """Test that unit prices come from inventory, not from the request."""
        item = client.get("/api/inventory").json()[0]
        response = client.post("/api/restocking/orders", json={
            "budget": 100000,
            "items": [{"sku": item["sku"], "quantity": 2, "unit_price": 0.01}],
        })
        assert response.status_code == 201
        order = response.json()
        assert order["items"][0]["unit_price"] == item["unit_cost"]
        assert abs(order["total_value"] - 2 * item["unit_cost"]) < 0.01
