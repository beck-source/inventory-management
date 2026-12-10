"""
Tests for reports API endpoints (quarterly performance and monthly trends).
"""
import pytest


class TestQuarterlyReports:
    """Test suite for the quarterly report endpoint."""

    def test_get_quarterly_reports(self, client):
        """Test getting quarterly reports without filters."""
        response = client.get("/api/reports/quarterly")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        for field in ["quarter", "total_orders", "total_revenue", "delivered_orders",
                      "avg_order_value", "fulfillment_rate"]:
            assert field in data[0]

    def test_quarterly_sorted_chronologically(self, client):
        """Test quarters come back in chronological order."""
        quarters = [q["quarter"] for q in client.get("/api/reports/quarterly").json()]
        # 'Q1-2025' -> (year, quarter number)
        keys = [(q.split("-")[1], q.split("-")[0]) for q in quarters]
        assert keys == sorted(keys)

    def test_quarterly_revenue_has_no_float_noise(self, client):
        """Test summed revenue is rounded to cents (e.g. not 7551977.410000001)."""
        for q in client.get("/api/reports/quarterly").json():
            assert q["total_revenue"] == round(q["total_revenue"], 2)
            assert q["avg_order_value"] == round(q["avg_order_value"], 2)

    def test_quarterly_calculations(self, client):
        """Test average order value and fulfillment rate follow from the totals."""
        for q in client.get("/api/reports/quarterly").json():
            assert q["total_orders"] > 0
            assert abs(q["avg_order_value"] - q["total_revenue"] / q["total_orders"]) < 0.01
            expected_rate = q["delivered_orders"] / q["total_orders"] * 100
            assert abs(q["fulfillment_rate"] - expected_rate) < 0.1
            assert 0 <= q["fulfillment_rate"] <= 100

    def test_quarterly_matches_orders_endpoint(self, client):
        """Test the report totals agree with the raw orders."""
        orders = client.get("/api/orders").json()
        report = client.get("/api/reports/quarterly").json()
        assert sum(q["total_orders"] for q in report) == len(orders)
        assert abs(sum(q["total_revenue"] for q in report)
                   - sum(o["total_value"] for o in orders)) < 0.05 * len(report)

    def test_quarterly_filter_by_warehouse(self, client):
        """Test the warehouse filter narrows the report to that warehouse's orders."""
        orders = client.get("/api/orders?warehouse=Tokyo").json()
        report = client.get("/api/reports/quarterly?warehouse=Tokyo").json()
        assert sum(q["total_orders"] for q in report) == len(orders)
        assert 0 < len(orders) < len(client.get("/api/orders").json())

    def test_quarterly_filter_by_category(self, client):
        """Test the category filter is case-insensitive like the orders endpoint."""
        orders = client.get("/api/orders?category=Sensors").json()
        report = client.get("/api/reports/quarterly?category=sensors").json()
        assert sum(q["total_orders"] for q in report) == len(orders)

    def test_quarterly_filter_by_status(self, client):
        """Test filtering by Delivered gives a 100% fulfillment rate."""
        report = client.get("/api/reports/quarterly?status=Delivered").json()
        assert len(report) > 0
        for q in report:
            assert q["fulfillment_rate"] == 100
            assert q["delivered_orders"] == q["total_orders"]

    def test_quarterly_filter_by_quarter(self, client):
        """Test the month filter accepts a quarter label."""
        report = client.get("/api/reports/quarterly?month=Q2-2025").json()
        assert [q["quarter"] for q in report] == ["Q2-2025"]

    def test_quarterly_filter_by_month(self, client):
        """Test a single month yields only the quarter that contains it."""
        report = client.get("/api/reports/quarterly?month=2025-05").json()
        assert [q["quarter"] for q in report] == ["Q2-2025"]

    def test_quarterly_all_filters_are_ignored(self, client):
        """Test 'all' behaves like no filter."""
        plain = client.get("/api/reports/quarterly").json()
        with_all = client.get(
            "/api/reports/quarterly?warehouse=all&category=all&status=all&month=all"
        ).json()
        assert plain == with_all

    def test_quarterly_no_matches_returns_empty_list(self, client):
        """Test filters that match nothing give an empty list, not an error."""
        response = client.get("/api/reports/quarterly?warehouse=Atlantis")
        assert response.status_code == 200
        assert response.json() == []


class TestMonthlyTrends:
    """Test suite for the monthly trends endpoint."""

    def test_get_monthly_trends(self, client):
        """Test getting monthly trends without filters."""
        response = client.get("/api/reports/monthly-trends")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
        for field in ["month", "order_count", "revenue", "delivered_count"]:
            assert field in data[0]

    def test_monthly_sorted_and_formatted(self, client):
        """Test months are YYYY-MM and in ascending order."""
        months = [m["month"] for m in client.get("/api/reports/monthly-trends").json()]
        assert months == sorted(months)
        for month in months:
            year, number = month.split("-")
            assert len(year) == 4 and 1 <= int(number) <= 12

    def test_monthly_revenue_has_no_float_noise(self, client):
        """Test summed revenue is rounded to cents."""
        for m in client.get("/api/reports/monthly-trends").json():
            assert m["revenue"] == round(m["revenue"], 2)

    def test_monthly_matches_orders_endpoint(self, client):
        """Test the monthly counts add up to the raw orders."""
        orders = client.get("/api/orders").json()
        trends = client.get("/api/reports/monthly-trends").json()
        assert sum(m["order_count"] for m in trends) == len(orders)

    def test_monthly_matches_quarterly(self, client):
        """Test monthly and quarterly reports agree on total orders."""
        quarterly = client.get("/api/reports/quarterly").json()
        monthly = client.get("/api/reports/monthly-trends").json()
        assert sum(q["total_orders"] for q in quarterly) == sum(m["order_count"] for m in monthly)

    def test_monthly_filter_by_warehouse(self, client):
        """Test the warehouse filter applies to monthly trends too."""
        orders = client.get("/api/orders?warehouse=London").json()
        trends = client.get("/api/reports/monthly-trends?warehouse=London").json()
        assert sum(m["order_count"] for m in trends) == len(orders)

    def test_monthly_filter_by_month(self, client):
        """Test filtering to one month returns just that month."""
        trends = client.get("/api/reports/monthly-trends?month=2025-03").json()
        assert [m["month"] for m in trends] == ["2025-03"]

    def test_monthly_filter_by_quarter(self, client):
        """Test filtering to a quarter returns only its months."""
        trends = client.get("/api/reports/monthly-trends?month=Q1-2025").json()
        assert [m["month"] for m in trends] == ["2025-01", "2025-02", "2025-03"]

    def test_monthly_delivered_count_never_exceeds_orders(self, client):
        """Test delivered orders are a subset of each month's orders."""
        for m in client.get("/api/reports/monthly-trends").json():
            assert 0 <= m["delivered_count"] <= m["order_count"]

    def test_monthly_no_matches_returns_empty_list(self, client):
        """Test filters that match nothing give an empty list, not an error."""
        response = client.get("/api/reports/monthly-trends?category=Nonexistent")
        assert response.status_code == 200
        assert response.json() == []
