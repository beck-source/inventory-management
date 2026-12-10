"""
Tests for reports API endpoints (quarterly and monthly trends).
"""
import pytest


class TestReportsEndpoints:
    """Test suite for reports endpoints and their global-filter support."""

    def test_get_quarterly_reports(self, client):
        """Test getting quarterly reports without filters."""
        response = client.get("/api/reports/quarterly")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        for q in data:
            for field in ("quarter", "total_orders", "total_revenue",
                          "avg_order_value", "fulfillment_rate"):
                assert field in q
            assert 0 <= q["fulfillment_rate"] <= 100

    def test_quarterly_reports_sorted_chronologically(self, client):
        """Test that quarters are ordered by year then quarter number."""
        data = client.get("/api/reports/quarterly").json()
        keys = [(q["quarter"][3:], q["quarter"][:2]) for q in data]
        assert keys == sorted(keys)

    def test_get_monthly_trends(self, client):
        """Test getting monthly trends without filters."""
        response = client.get("/api/reports/monthly-trends")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        for m in data:
            assert "month" in m
            assert "order_count" in m
            assert "revenue" in m
        months = [m["month"] for m in data]
        assert months == sorted(months)

    def test_monthly_trends_match_orders_by_warehouse(self, client):
        """Test that the warehouse filter is applied, cross-checked against /api/orders."""
        orders = client.get("/api/orders?warehouse=Tokyo").json()
        trends = client.get("/api/reports/monthly-trends?warehouse=Tokyo").json()

        assert sum(m["order_count"] for m in trends) == len(orders)
        assert abs(sum(m["revenue"] for m in trends)
                   - sum(o["total_value"] for o in orders)) < 0.01

    def test_quarterly_reports_match_orders_multiple_filters(self, client):
        """Test that combined category/status filters are applied to quarterly totals."""
        query = "category=Sensors&status=Delivered"
        orders = client.get(f"/api/orders?{query}").json()
        quarters = client.get(f"/api/reports/quarterly?{query}").json()

        assert sum(q["total_orders"] for q in quarters) == len(orders)
        # Only delivered orders were included, so fulfillment must be 100%
        for q in quarters:
            assert q["fulfillment_rate"] == 100.0

    def test_reports_filtered_by_quarter(self, client):
        """Test that a quarter period filter limits results to that quarter."""
        quarters = client.get("/api/reports/quarterly?month=Q2-2025").json()
        assert [q["quarter"] for q in quarters] == ["Q2-2025"]

        trends = client.get("/api/reports/monthly-trends?month=Q2-2025").json()
        assert {m["month"] for m in trends} <= {"2025-04", "2025-05", "2025-06"}

    def test_monthly_trends_filtered_by_month(self, client):
        """Test that a single-month filter returns only that month."""
        trends = client.get("/api/reports/monthly-trends?month=2025-03").json()
        assert [m["month"] for m in trends] == ["2025-03"]

    def test_reports_empty_for_unmatched_filter(self, client):
        """Test that unmatched filters return empty lists rather than errors."""
        for path in ("/api/reports/quarterly", "/api/reports/monthly-trends"):
            response = client.get(f"{path}?warehouse=Nowhere")
            assert response.status_code == 200
            assert response.json() == []
