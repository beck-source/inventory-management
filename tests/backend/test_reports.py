"""
Tests for reports API endpoints (quarterly performance and monthly trends).
"""
import pytest


class TestReportsEndpoints:
    """Test suite for report endpoints, including the global filters."""

    def test_quarterly_unfiltered_matches_order_total(self, client):
        """Test that quarterly totals add up to every order dated within a known quarter."""
        quarters = client.get("/api/reports/quarterly").json()
        orders = client.get("/api/orders").json()

        assert sum(q["total_orders"] for q in quarters) == len(orders)
        assert [q["quarter"] for q in quarters] == sorted(q["quarter"] for q in quarters)

    def test_monthly_trends_unfiltered_matches_order_total(self, client):
        """Test that monthly counts add up to the total number of orders."""
        months = client.get("/api/reports/monthly-trends").json()
        orders = client.get("/api/orders").json()

        assert sum(m["order_count"] for m in months) == len(orders)

    def test_warehouse_filter_narrows_both_reports(self, client):
        """Test that the warehouse filter is applied to both report endpoints."""
        expected = len(client.get("/api/orders?warehouse=Tokyo").json())
        assert 0 < expected < len(client.get("/api/orders").json())

        quarterly = client.get("/api/reports/quarterly?warehouse=Tokyo").json()
        monthly = client.get("/api/reports/monthly-trends?warehouse=Tokyo").json()

        assert sum(q["total_orders"] for q in quarterly) == expected
        assert sum(m["order_count"] for m in monthly) == expected

    def test_month_filter_limits_months_returned(self, client):
        """Test that a single-month filter returns only that month."""
        monthly = client.get("/api/reports/monthly-trends?month=2025-01").json()
        assert [m["month"] for m in monthly] == ["2025-01"]

    def test_quarter_filter_limits_quarters_returned(self, client):
        """Test that a quarter filter returns only that quarter."""
        quarterly = client.get("/api/reports/quarterly?month=Q2-2025").json()
        assert [q["quarter"] for q in quarterly] == ["Q2-2025"]

    def test_all_values_behave_like_no_filter(self, client):
        """Test that 'all' is treated as no filter, as the frontend may send it."""
        base = client.get("/api/reports/quarterly").json()
        filtered = client.get("/api/reports/quarterly?warehouse=all&category=all&status=all&month=all").json()
        assert filtered == base

    def test_fulfillment_rate_is_a_percentage(self, client):
        """Test that fulfillment rate stays within 0-100 for every quarter."""
        for q in client.get("/api/reports/quarterly").json():
            assert 0 <= q["fulfillment_rate"] <= 100
