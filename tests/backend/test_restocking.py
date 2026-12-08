import pytest
import mock_data


@pytest.fixture(autouse=True)
def clear_restock_orders():
    """Restock orders live in module-level memory; isolate each test."""
    mock_data.restock_orders.clear()
    yield
    mock_data.restock_orders.clear()


class TestRestockRecommendations:
    def test_zero_budget_returns_no_items(self, client):
        data = client.get("/api/restocking/recommendations?budget=0").json()
        assert data["items"] == []
        assert data["total_cost"] == 0

    def test_total_never_exceeds_budget(self, client):
        for budget in (100, 1000, 5000, 20000, 100000):
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget
            assert abs(data["remaining_budget"] - (budget - data["total_cost"])) < 0.01

    def test_excludes_decreasing_trend(self, client):
        data = client.get("/api/restocking/recommendations?budget=100000").json()
        assert all(i["trend"] != "decreasing" for i in data["items"])

    def test_larger_budget_buys_more(self, client):
        small = client.get("/api/restocking/recommendations?budget=500").json()
        large = client.get("/api/restocking/recommendations?budget=50000").json()
        assert large["total_cost"] >= small["total_cost"]

    def test_negative_budget_rejected(self, client):
        assert client.get("/api/restocking/recommendations?budget=-5").status_code == 422

    @pytest.mark.parametrize("bad", ["nan", "inf"])
    def test_non_finite_budget_rejected(self, client, bad):
        assert client.get(f"/api/restocking/recommendations?budget={bad}").status_code == 422

    def test_highest_demand_gap_first(self, client):
        items = client.get("/api/restocking/recommendations?budget=100000").json()["items"]
        gaps = {"WDG-001": 150, "FLT-405": 150, "GSK-203": 100}
        ranked = [gaps.get(i["sku"], 0) for i in items]
        assert ranked == sorted(ranked, reverse=True)


class TestRestockOrders:
    def test_create_and_list_order(self, client):
        resp = client.post("/api/restock-orders", json={
            "items": [{"sku": "WDG-001", "quantity": 10}, {"sku": "GSK-203", "quantity": 1}],
            "budget": 5000,
        })
        assert resp.status_code == 201
        order = resp.json()
        assert order["status"] == "Submitted"
        assert order["lead_time_days"] == 7  # longest item lead time (WDG-001)
        assert abs(order["total_cost"] - (10 * 42.5 + 15.75)) < 0.01

        listed = client.get("/api/restock-orders").json()
        assert len(listed) == 1 and listed[0]["order_number"] == order["order_number"]

    def test_newest_first(self, client):
        for _ in range(2):
            client.post("/api/restock-orders", json={"items": [{"sku": "FLT-405", "quantity": 1}], "budget": 100})
        numbers = [o["order_number"] for o in client.get("/api/restock-orders").json()]
        assert numbers == ["RST-0002", "RST-0001"]

    def test_empty_items_rejected(self, client):
        assert client.post("/api/restock-orders", json={"items": [], "budget": 100}).status_code == 400

    def test_unknown_sku_rejected(self, client):
        resp = client.post("/api/restock-orders", json={"items": [{"sku": "NOPE-1", "quantity": 1}], "budget": 100})
        assert resp.status_code == 400

    def test_non_positive_quantity_rejected(self, client):
        resp = client.post("/api/restock-orders", json={"items": [{"sku": "FLT-405", "quantity": 0}], "budget": 100})
        assert resp.status_code == 422

    def test_over_budget_rejected(self, client):
        resp = client.post("/api/restock-orders", json={"items": [{"sku": "MTR-304", "quantity": 10}], "budget": 100})
        assert resp.status_code == 400

    def test_duplicate_sku_rejected(self, client):
        resp = client.post("/api/restock-orders", json={
            "items": [{"sku": "FLT-405", "quantity": 1}, {"sku": "FLT-405", "quantity": 1}], "budget": 100})
        assert resp.status_code == 400

    def test_decreasing_trend_rejected(self, client):
        resp = client.post("/api/restock-orders", json={"items": [{"sku": "MTR-304", "quantity": 1}], "budget": 1000})
        assert resp.status_code == 400

    def test_quantity_above_need_rejected(self, client):
        # FLT-405 needs 950 - 520 = 430 units
        resp = client.post("/api/restock-orders", json={"items": [{"sku": "FLT-405", "quantity": 431}], "budget": 100000})
        assert resp.status_code == 400
