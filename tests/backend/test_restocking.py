"""
Tests for the restocking recommendation and restocking order endpoints.
"""
import main


class TestRestockingRecommendations:
    def test_zero_budget_recommends_nothing(self, client):
        data = client.get("/api/restocking/recommendations?budget=0").json()
        assert data["items"] == []
        assert data["total_cost"] == 0

    def test_recommendations_stay_within_budget(self, client):
        data = client.get("/api/restocking/recommendations?budget=20000").json()
        assert data["items"]
        assert data["total_cost"] <= 20000
        assert round(data["total_cost"] + data["remaining_budget"], 2) == 20000

    def test_ranked_by_shortfall_descending(self, client):
        items = client.get("/api/restocking/recommendations?budget=500000").json()["items"]
        shortfalls = [i["shortfall"] for i in items]
        assert shortfalls == sorted(shortfalls, reverse=True)
        assert all(s > 0 for s in shortfalls)

    def test_warehouse_filter(self, client):
        items = client.get("/api/restocking/recommendations?budget=500000&warehouse=Tokyo").json()["items"]
        assert items and all(i["warehouse"] == "Tokyo" for i in items)

    def test_negative_budget_rejected(self, client):
        assert client.get("/api/restocking/recommendations?budget=-1").status_code == 400


class TestRestockingOrders:
    def setup_method(self):
        main.restocking_orders.clear()

    def test_create_and_list_order(self, client):
        rec = client.get("/api/restocking/recommendations?budget=500000").json()["items"]
        body = {"budget": 500000, "items": [
            {"item_sku": i["item_sku"], "quantity": i["recommended_quantity"]} for i in rec]}
        response = client.post("/api/restocking-orders", json=body)
        assert response.status_code == 201
        order = response.json()
        assert order["lead_time_days"] == max(i["lead_time_days"] for i in rec)
        assert order["total_value"] == round(sum(i["line_total"] for i in rec), 2)

        listed = client.get("/api/restocking-orders").json()
        assert [o["id"] for o in listed] == [order["id"]]

    def test_over_budget_rejected(self, client):
        body = {"budget": 1, "items": [{"item_sku": "MTR-304", "quantity": 10}]}
        assert client.post("/api/restocking-orders", json=body).status_code == 400

    def test_unknown_sku_and_bad_quantity_rejected(self, client):
        assert client.post("/api/restocking-orders",
                           json={"budget": 1000, "items": [{"item_sku": "NOPE", "quantity": 1}]}).status_code == 400
        assert client.post("/api/restocking-orders",
                           json={"budget": 1000, "items": [{"item_sku": "MTR-304", "quantity": 0}]}).status_code == 400
        assert client.post("/api/restocking-orders", json={"budget": 1000, "items": []}).status_code == 400
