"""
Tests for reports API endpoints (quarterly performance and monthly trends).
"""
import pytest


class TestReportsEndpoints:
    """Test suite for report endpoints and their global filter support."""

    def test_get_quarterly_reports(self, client):
        """Test getting quarterly reports without filters."""
        response = client.get("/api/reports/quarterly")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        for quarter in data:
            for field in ["quarter", "total_orders", "total_revenue",
                          "delivered_orders", "avg_order_value", "fulfillment_rate"]:
                assert field in quarter
            assert 0 <= quarter["fulfillment_rate"] <= 100

    def test_get_monthly_trends(self, client):
        """Test getting monthly trends without filters."""
        response = client.get("/api/reports/monthly-trends")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        months = [m["month"] for m in data]
        assert months == sorted(months)
        for month in data:
            assert len(month["month"]) == 7  # YYYY-MM

    def test_monthly_trends_match_orders(self, client):
        """Test that monthly totals match the raw orders endpoint."""
        orders = client.get("/api/orders").json()
        trends = client.get("/api/reports/monthly-trends").json()

        assert sum(m["order_count"] for m in trends) == len(orders)
        expected_revenue = sum(o["total_value"] for o in orders)
        assert abs(sum(m["revenue"] for m in trends) - expected_revenue) < 1

    def test_quarterly_matches_monthly(self, client):
        """Test that quarterly totals agree with monthly totals."""
        quarters = client.get("/api/reports/quarterly").json()
        months = client.get("/api/reports/monthly-trends").json()

        assert sum(q["total_orders"] for q in quarters) == sum(m["order_count"] for m in months)

    @pytest.mark.parametrize("query, field, expected", [
        ("warehouse=Tokyo", "warehouse", "Tokyo"),
        ("category=Sensors", "category", "Sensors"),
        ("status=Delivered", "status", "Delivered"),
    ])
    def test_reports_respect_single_filter(self, client, query, field, expected):
        """Test that each global filter narrows reports like it narrows /api/orders."""
        orders = client.get(f"/api/orders?{query}").json()
        assert all(o[field].lower() == expected.lower() for o in orders)

        trends = client.get(f"/api/reports/monthly-trends?{query}").json()
        quarters = client.get(f"/api/reports/quarterly?{query}").json()

        assert sum(m["order_count"] for m in trends) == len(orders)
        assert sum(q["total_orders"] for q in quarters) == len(orders)

    def test_reports_filter_by_month(self, client):
        """Test that a single-month filter returns only that month."""
        trends = client.get("/api/reports/monthly-trends?month=2025-03").json()
        assert [m["month"] for m in trends] == ["2025-03"]

        quarters = client.get("/api/reports/quarterly?month=2025-03").json()
        assert [q["quarter"] for q in quarters] == ["Q1-2025"]

    def test_reports_filter_by_quarter(self, client):
        """Test that a quarter filter returns the three months of that quarter."""
        trends = client.get("/api/reports/monthly-trends?month=Q2-2025").json()
        assert [m["month"] for m in trends] == ["2025-04", "2025-05", "2025-06"]

        quarters = client.get("/api/reports/quarterly?month=Q2-2025").json()
        assert [q["quarter"] for q in quarters] == ["Q2-2025"]

    def test_reports_multiple_filters(self, client):
        """Test combined filters match the orders endpoint."""
        query = "warehouse=London&category=Sensors&status=Delivered&month=Q1-2025"
        orders = client.get(f"/api/orders?{query}").json()
        trends = client.get(f"/api/reports/monthly-trends?{query}").json()

        assert sum(m["order_count"] for m in trends) == len(orders)
        for m in trends:
            # status=Delivered means every order in the bucket is delivered
            assert m["delivered_count"] == m["order_count"]

    def test_reports_empty_result(self, client):
        """Test that a filter matching nothing returns empty lists, not an error."""
        for path in ["/api/reports/quarterly", "/api/reports/monthly-trends"]:
            response = client.get(f"{path}?warehouse=Nowhere")
            assert response.status_code == 200
            assert response.json() == []
