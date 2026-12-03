"""
Tests for restocking recommendation endpoint.
"""
import pytest


class TestRestockingEndpoints:
    """Test suite for restocking recommendation endpoints."""

    def test_get_recommendations_structure(self, client):
        """Test the response has the expected top-level and item fields."""
        response = client.get("/api/restocking/recommendations?budget=10000")
        assert response.status_code == 200

        data = response.json()
        assert "budget" in data
        assert "total_cost" in data
        assert "remaining_budget" in data
        assert isinstance(data["recommendations"], list)

        for item in data["recommendations"]:
            for field in ["sku", "name", "demand_gap", "quantity", "unit_cost", "line_cost", "lead_time_days"]:
                assert field in item

    def test_zero_budget_recommends_nothing(self, client):
        """Test that a zero budget yields no recommendations."""
        response = client.get("/api/restocking/recommendations?budget=0")
        data = response.json()
        assert data["recommendations"] == []
        assert data["total_cost"] == 0

    def test_negative_budget_rejected(self, client):
        """Test that a negative budget is rejected with 400."""
        response = client.get("/api/restocking/recommendations?budget=-5")
        assert response.status_code == 400

    def test_spend_never_exceeds_budget(self, client):
        """Test that total cost stays within the budget."""
        for budget in [100, 1000, 5000, 50000]:
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget
            assert data["remaining_budget"] >= 0
            assert data["total_cost"] + data["remaining_budget"] == pytest.approx(budget)

    def test_quantity_equals_demand_gap(self, client):
        """Test that each recommendation buys exactly the demand gap."""
        data = client.get("/api/restocking/recommendations?budget=1000000").json()
        for item in data["recommendations"]:
            assert item["quantity"] == item["demand_gap"]
            assert item["demand_gap"] > 0
            assert item["line_cost"] == pytest.approx(item["quantity"] * item["unit_cost"], abs=0.01)

    def test_ranked_by_largest_gap(self, client):
        """Test that recommendations are ordered by demand gap, descending."""
        data = client.get("/api/restocking/recommendations?budget=1000000").json()
        gaps = [item["demand_gap"] for item in data["recommendations"]]
        assert gaps == sorted(gaps, reverse=True)

    def test_skips_expensive_item_and_keeps_filling(self, client):
        """Test that an item too costly for the remaining budget is skipped, not a stop signal."""
        # At budget 1000, FLT-405 (gap 450, $2880) and WDG-001 (gap 330, $4125) are
        # too costly and get skipped, but GSK-203 (gap 250, $800) still fits. A
        # loop that stopped at the first unaffordable item would return nothing.
        data = client.get("/api/restocking/recommendations?budget=1000").json()
        skus = [item["sku"] for item in data["recommendations"]]
        assert skus == ["GSK-203"]
        assert data["total_cost"] == pytest.approx(800.0)
