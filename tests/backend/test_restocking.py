"""
Tests for the restocking recommendation and restock order endpoints.
"""


class TestRestockRecommendations:
    def test_zero_budget_recommends_nothing(self, client):
        data = client.get("/api/restocking/recommendations?budget=0").json()
        assert data["recommended"] == []
        assert data["total_cost"] == 0
        assert data["remaining_budget"] == 0

    def test_recommendations_never_exceed_budget(self, client):
        for budget in (500, 5000, 25000, 100000):
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget
            assert data["remaining_budget"] >= 0

    def test_large_budget_covers_every_shortfall(self, client):
        data = client.get("/api/restocking/recommendations?budget=1000000").json()
        assert data["recommended"]
        assert all(not r["partial"] for r in data["recommended"])
        # Items with no shortfall are reported as skipped, not recommended
        assert {s["reason"] for s in data["skipped"]} == {"no_shortfall"}

    def test_ranked_by_growth(self, client):
        data = client.get("/api/restocking/recommendations?budget=1000000").json()
        growth = [r["growth_pct"] for r in data["recommended"]]
        assert growth == sorted(growth, reverse=True)

    def test_unaffordable_items_are_skipped(self, client):
        # Cheapest shortfall item costs more than $100 per unit batch of 1, so $100 buys little
        data = client.get("/api/restocking/recommendations?budget=100").json()
        assert data["total_cost"] <= 100
        assert any(s["reason"] == "over_budget" for s in data["skipped"])

    def test_lead_time_is_longest_recommended_item(self, client):
        data = client.get("/api/restocking/recommendations?budget=1000000").json()
        assert data["lead_time_days"] == max(r["lead_time_days"] for r in data["recommended"])


class TestRestockOrders:
    def _payload(self, client, budget=1000000):
        rec = client.get(f"/api/restocking/recommendations?budget={budget}").json()
        items = [{"sku": r["sku"], "quantity": r["quantity"]} for r in rec["recommended"]]
        return {"budget": budget, "items": items}, rec

    def test_create_order(self, client):
        payload, rec = self._payload(client)
        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 201
        order = response.json()
        assert order["status"] == "Submitted"
        assert order["total_cost"] == rec["total_cost"]
        assert order["lead_time_days"] == rec["lead_time_days"]

    def test_empty_order_rejected(self, client):
        response = client.post("/api/restock-orders", json={"budget": 1000, "items": []})
        assert response.status_code == 400

    def test_over_budget_rejected(self, client):
        payload, _ = self._payload(client)
        payload["budget"] = 1
        assert client.post("/api/restock-orders", json=payload).status_code == 400

    def test_unknown_sku_rejected(self, client):
        payload = {"budget": 1000, "items": [{"sku": "NOPE-000", "quantity": 1}]}
        assert client.post("/api/restock-orders", json=payload).status_code == 400

    def test_client_cannot_underprice_items(self, client):
        # unit_cost sent by the client must be ignored in favour of inventory pricing
        payload = {"budget": 100, "items": [{"sku": "SRV-302", "quantity": 1, "unit_cost": 0.01}]}
        assert client.post("/api/restock-orders", json=payload).status_code == 400

    def test_list_orders_newest_first(self, client):
        payload, _ = self._payload(client)
        client.post("/api/restock-orders", json=payload)
        client.post("/api/restock-orders", json=payload)
        orders = client.get("/api/restock-orders").json()
        assert len(orders) == 2
        assert orders[0]["order_number"] > orders[1]["order_number"]
