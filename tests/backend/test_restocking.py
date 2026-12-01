"""
Tests for the restocking endpoints.
"""
import pytest

from mock_data import submitted_orders


@pytest.fixture(autouse=True)
def clear_submitted_orders():
    # Submitted orders live in a module-level list, so reset it between tests
    submitted_orders.clear()
    yield
    submitted_orders.clear()


class TestRecommendations:
    def test_zero_budget_recommends_nothing(self, client):
        data = client.get("/api/restocking/recommendations?budget=0").json()
        assert data["items"] == []
        assert data["total_cost"] == 0

    def test_negative_budget_rejected(self, client):
        assert client.get("/api/restocking/recommendations?budget=-1").status_code == 400

    def test_recommendations_fit_budget_and_ranked_by_growth(self, client):
        data = client.get("/api/restocking/recommendations?budget=40000").json()
        assert data["total_cost"] <= 40000
        assert data["remaining_budget"] == pytest.approx(40000 - data["total_cost"])
        growth = [i["growth"] for i in data["items"]]
        assert growth == sorted(growth, reverse=True)

    def test_declining_demand_never_recommended(self, client):
        data = client.get("/api/restocking/recommendations?budget=1000000").json()
        assert "MTR-304" not in [i["sku"] for i in data["items"]]

    def test_full_cost_budget_recommends_every_growing_item(self, client):
        full = client.get("/api/restocking/recommendations?budget=0").json()["full_cost"]
        data = client.get(f"/api/restocking/recommendations?budget={full}").json()
        assert len(data["items"]) == 8


class TestSubmitOrder:
    def test_submit_order_uses_catalog_prices_and_max_lead_time(self, client):
        response = client.post("/api/restocking/orders", json={
            "budget": 50000,
            "items": [{"sku": "FLT-405", "quantity": 100}, {"sku": "VLV-506", "quantity": 10}],
        })
        assert response.status_code == 201
        order = response.json()
        assert order["total_value"] == 100 * 22 + 10 * 140
        # Slowest item (VLV-506, 14 days) sets the order lead time
        assert order["lead_time_days"] == 14
        assert order["status"] == "Submitted"

    def test_submitted_order_is_listed_newest_first(self, client):
        for sku in ("FLT-405", "GSK-203"):
            client.post("/api/restocking/orders", json={"budget": 10000, "items": [{"sku": sku, "quantity": 1}]})
        listed = client.get("/api/restocking/orders").json()
        assert [o["items"][0]["sku"] for o in listed] == ["GSK-203", "FLT-405"]

    def test_order_over_budget_rejected(self, client):
        response = client.post("/api/restocking/orders", json={
            "budget": 100, "items": [{"sku": "FLT-405", "quantity": 100}],
        })
        assert response.status_code == 400

    def test_unknown_sku_and_empty_order_rejected(self, client):
        assert client.post("/api/restocking/orders", json={"budget": 100, "items": [{"sku": "NOPE", "quantity": 1}]}).status_code == 400
        assert client.post("/api/restocking/orders", json={"budget": 100, "items": []}).status_code == 400
