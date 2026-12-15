"""Tests for forecast-driven restocking recommendations and submitted orders."""

def test_recommendations_only_include_forecasts_with_inventory_cost(client):
    response = client.get("/api/restocking/recommendations")

    assert response.status_code == 200
    recommendations = response.json()
    assert recommendations
    assert all(item["quantity"] > 0 for item in recommendations)
    assert all(item["estimated_cost"] == round(item["quantity"] * item["unit_cost"], 2) for item in recommendations)
    assert {item["sku"] for item in recommendations} == {item["sku"] for item in client.get("/api/inventory").json()} & {
        item["item_sku"] for item in client.get("/api/demand").json()
    }


def test_submit_restock_order_and_list_it(client, submitted_restock_orders):
    response = client.post("/api/restocking/orders", json={
        "budget": 100,
        "items": [{"sku": "PSU-501", "quantity": 2}],
    })

    assert response.status_code == 201
    order = response.json()
    assert order["status"] == "Submitted"
    assert order["lead_time_days"] == 14
    assert order["total_value"] == 37.98
    assert order["items"][0]["sku"] == "PSU-501"
    assert len(submitted_restock_orders) == 1
    assert client.get("/api/restocking/orders").json()[0]["id"] == order["id"]


def test_submit_rejects_order_over_budget(client):
    response = client.post("/api/restocking/orders", json={
        "budget": 10,
        "items": [{"sku": "PSU-501", "quantity": 2}],
    })

    assert response.status_code == 400
    assert "budget" in response.json()["detail"].lower()


def test_submit_rejects_unmatched_forecast_sku(client):
    response = client.post("/api/restocking/orders", json={
        "budget": 1000,
        "items": [{"sku": "WDG-001", "quantity": 1}],
    })

    assert response.status_code == 400
    assert "eligible" in response.json()["detail"].lower()
