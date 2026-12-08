"""
Tests for restocking API endpoints.
"""
from datetime import date, timedelta


class TestRestockingRecommendations:
    """Test suite for budget-based restocking recommendations."""

    def test_zero_budget_returns_no_items(self, client):
        """A zero budget recommends nothing."""
        response = client.get("/api/restocking/recommendations?budget=0")
        assert response.status_code == 200

        data = response.json()
        assert data["items"] == []
        assert data["total_cost"] == 0
        assert data["lead_time_days"] == 0

    def test_negative_budget_rejected(self, client):
        """Negative budgets are a client error."""
        response = client.get("/api/restocking/recommendations?budget=-5")
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_recommendations_respect_budget(self, client):
        """Total cost never exceeds the budget and the totals add up."""
        budget = 5000
        data = client.get(f"/api/restocking/recommendations?budget={budget}").json()

        assert len(data["items"]) > 0
        assert data["total_cost"] <= budget
        assert abs(data["total_cost"] + data["remaining_budget"] - budget) < 0.01
        for item in data["items"]:
            assert item["quantity"] > 0
            assert abs(item["line_total"] - item["quantity"] * item["unit_cost"]) < 0.01

    def test_increasing_trend_ranked_first(self, client):
        """Increasing-demand items come before stable/decreasing ones."""
        data = client.get("/api/restocking/recommendations?budget=100000").json()
        trends = [i["trend"] for i in data["items"]]
        rank = {"increasing": 0, "stable": 1, "decreasing": 2}
        assert [rank[t] for t in trends] == sorted(rank[t] for t in trends)

    def test_quantity_capped_at_shortfall(self, client):
        """With a huge budget, quantity equals forecast minus stock on hand."""
        demand = {d["item_sku"]: d for d in client.get("/api/demand").json()}
        data = client.get("/api/restocking/recommendations?budget=1000000").json()
        for item in data["items"]:
            d = demand[item["sku"]]
            assert item["quantity"] == d["forecasted_demand"] - d["quantity_on_hand"]

    def test_lead_time_is_slowest_item(self, client):
        """Order lead time is the max lead time among recommended items."""
        data = client.get("/api/restocking/recommendations?budget=5000").json()
        assert data["lead_time_days"] == max(i["lead_time_days"] for i in data["items"])


class TestRestockingOrders:
    """Test suite for submitting and listing restocking orders."""

    def _recommend(self, client, budget):
        data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
        return [{"sku": i["sku"], "quantity": i["quantity"]} for i in data["items"]], data

    def test_create_order(self, client):
        """Submitting an order stores it with lead time and delivery date."""
        lines, rec = self._recommend(client, 5000)
        response = client.post("/api/restocking/orders", json={"budget": 5000, "items": lines})
        assert response.status_code == 201

        order = response.json()
        assert order["status"] == "Submitted"
        assert abs(order["total_cost"] - rec["total_cost"]) < 0.01
        assert order["lead_time_days"] == rec["lead_time_days"]
        expected = date.today() + timedelta(days=rec["lead_time_days"])
        assert order["expected_delivery_date"] == expected.isoformat()

    def test_created_order_is_listed(self, client):
        """A created order appears in the list, newest first."""
        lines, _ = self._recommend(client, 3000)
        created = client.post("/api/restocking/orders", json={"budget": 3000, "items": lines}).json()

        orders = client.get("/api/restocking/orders").json()
        assert orders[0]["id"] == created["id"]

    def test_empty_order_rejected(self, client):
        """An order with no items is rejected."""
        response = client.post("/api/restocking/orders", json={"budget": 1000, "items": []})
        assert response.status_code == 400

    def test_over_budget_rejected(self, client):
        """An order costing more than the budget is rejected."""
        lines, _ = self._recommend(client, 5000)
        response = client.post("/api/restocking/orders", json={"budget": 10, "items": lines})
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()

    def test_unknown_sku_rejected(self, client):
        """Unknown SKUs are rejected."""
        response = client.post(
            "/api/restocking/orders",
            json={"budget": 1000, "items": [{"sku": "NOPE-000", "quantity": 1}]},
        )
        assert response.status_code == 400

    def test_nonpositive_quantity_rejected(self, client):
        """Zero or negative quantities are rejected."""
        sku = client.get("/api/demand").json()[0]["item_sku"]
        response = client.post(
            "/api/restocking/orders",
            json={"budget": 1000, "items": [{"sku": sku, "quantity": 0}]},
        )
        assert response.status_code == 400
