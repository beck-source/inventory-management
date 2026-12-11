"""
Tests for reports API endpoints.
"""
import pytest


QUARTERLY_FIELDS = [
    "quarter", "total_orders", "total_revenue",
    "delivered_orders", "avg_order_value", "fulfillment_rate"
]
MONTHLY_FIELDS = ["month", "order_count", "revenue", "delivered_count"]


class TestQuarterlyReportEndpoints:
    """Test suite for the quarterly report endpoint."""

    def test_get_quarterly_reports(self, client):
        """Test getting quarterly reports without filters."""
        response = client.get("/api/reports/quarterly")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        for quarter in data:
            for field in QUARTERLY_FIELDS:
                assert field in quarter, f"Missing field {field}"

    def test_quarterly_reports_sorted(self, client):
        """Test that quarters are returned in order."""
        data = client.get("/api/reports/quarterly").json()
        quarters = [q["quarter"] for q in data]
        assert quarters == sorted(quarters)

    def test_quarterly_totals_match_orders(self, client):
        """Test that quarterly totals add up to the full orders list."""
        quarterly = client.get("/api/reports/quarterly").json()
        all_orders = client.get("/api/orders").json()

        assert sum(q["total_orders"] for q in quarterly) == len(all_orders)
        expected_revenue = sum(o["total_value"] for o in all_orders)
        assert abs(sum(q["total_revenue"] for q in quarterly) - expected_revenue) < 0.05

    def test_quarterly_calculations(self, client):
        """Test average order value and fulfillment rate calculations."""
        data = client.get("/api/reports/quarterly").json()

        for q in data:
            assert q["total_orders"] > 0
            assert abs(q["avg_order_value"] - q["total_revenue"] / q["total_orders"]) < 0.01
            expected_rate = q["delivered_orders"] / q["total_orders"] * 100
            assert abs(q["fulfillment_rate"] - expected_rate) < 0.1
            assert 0 <= q["fulfillment_rate"] <= 100

    def test_quarterly_revenue_rounded(self, client):
        """Test that revenue values are rounded to cents."""
        data = client.get("/api/reports/quarterly").json()

        for q in data:
            assert round(q["total_revenue"], 2) == q["total_revenue"]
            assert round(q["avg_order_value"], 2) == q["avg_order_value"]

    def test_get_quarterly_reports_by_warehouse(self, client):
        """Test filtering quarterly reports by warehouse."""
        data = client.get("/api/reports/quarterly?warehouse=Tokyo").json()
        tokyo_orders = client.get("/api/orders?warehouse=Tokyo").json()

        assert sum(q["total_orders"] for q in data) == len(tokyo_orders)

    def test_get_quarterly_reports_by_status(self, client):
        """Test that a Delivered-only filter gives a 100% fulfillment rate."""
        data = client.get("/api/reports/quarterly?status=Delivered").json()
        assert len(data) > 0

        for q in data:
            assert q["delivered_orders"] == q["total_orders"]
            assert q["fulfillment_rate"] == 100.0

    def test_get_quarterly_reports_by_quarter(self, client):
        """Test filtering quarterly reports to a single quarter."""
        data = client.get("/api/reports/quarterly?month=Q2-2025").json()

        assert [q["quarter"] for q in data] == ["Q2-2025"]

    def test_get_quarterly_reports_multiple_filters(self, client):
        """Test quarterly reports with combined filters."""
        params = "warehouse=London&category=Sensors&status=Shipped"
        data = client.get(f"/api/reports/quarterly?{params}").json()
        matching_orders = client.get(f"/api/orders?{params}").json()

        assert sum(q["total_orders"] for q in data) == len(matching_orders)

    def test_get_quarterly_reports_all_filter_values(self, client):
        """Test that 'all' filter values behave like no filters."""
        unfiltered = client.get("/api/reports/quarterly").json()
        all_values = client.get(
            "/api/reports/quarterly?warehouse=all&category=all&status=all&month=all"
        ).json()

        assert unfiltered == all_values

    def test_get_quarterly_reports_no_matches(self, client):
        """Test that filters matching nothing return an empty list."""
        response = client.get("/api/reports/quarterly?warehouse=Nowhere")
        assert response.status_code == 200
        assert response.json() == []


class TestMonthlyTrendEndpoints:
    """Test suite for the monthly trends endpoint."""

    def test_get_monthly_trends(self, client):
        """Test getting monthly trends without filters."""
        response = client.get("/api/reports/monthly-trends")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        for month in data:
            for field in MONTHLY_FIELDS:
                assert field in month, f"Missing field {field}"
            # Month keys are YYYY-MM
            assert len(month["month"]) == 7
            assert month["month"][4] == "-"

    def test_monthly_trends_sorted_and_unique(self, client):
        """Test that months are sorted and appear once each."""
        months = [m["month"] for m in client.get("/api/reports/monthly-trends").json()]
        assert months == sorted(months)
        assert len(months) == len(set(months))

    def test_monthly_trends_match_quarterly(self, client):
        """Test that monthly and quarterly totals agree."""
        monthly = client.get("/api/reports/monthly-trends").json()
        quarterly = client.get("/api/reports/quarterly").json()

        assert sum(m["order_count"] for m in monthly) == sum(q["total_orders"] for q in quarterly)
        assert abs(
            sum(m["revenue"] for m in monthly) - sum(q["total_revenue"] for q in quarterly)
        ) < 0.05

    def test_monthly_revenue_rounded(self, client):
        """Test that monthly revenue is rounded to cents."""
        for month in client.get("/api/reports/monthly-trends").json():
            assert round(month["revenue"], 2) == month["revenue"]
            assert month["delivered_count"] <= month["order_count"]

    def test_get_monthly_trends_by_month(self, client):
        """Test filtering monthly trends to a single month."""
        data = client.get("/api/reports/monthly-trends?month=2025-03").json()

        assert [m["month"] for m in data] == ["2025-03"]

    def test_get_monthly_trends_by_quarter(self, client):
        """Test filtering monthly trends to a quarter."""
        data = client.get("/api/reports/monthly-trends?month=Q3-2025").json()

        assert len(data) > 0
        for m in data:
            assert m["month"] in ["2025-07", "2025-08", "2025-09"]

    @pytest.mark.parametrize("param", [
        "warehouse=San Francisco",
        "category=Power Supplies",
        "status=Backordered",
    ])
    def test_get_monthly_trends_single_filter(self, client, param):
        """Test that each filter narrows monthly trends like /api/orders."""
        data = client.get(f"/api/reports/monthly-trends?{param}").json()
        matching_orders = client.get(f"/api/orders?{param}").json()

        assert sum(m["order_count"] for m in data) == len(matching_orders)
