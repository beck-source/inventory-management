"""
Tests for reports API endpoints (/api/reports/quarterly and /api/reports/monthly-trends).
"""
import pytest


def _quarter_of(order_date):
    """Independent re-implementation of the quarter bucketing, for cross-checking."""
    month = int(order_date[5:7])
    return f"Q{(month - 1) // 3 + 1}-{order_date[:4]}"


class TestQuarterlyReportsEndpoint:
    """Test suite for the quarterly report endpoint."""

    def test_get_quarterly_reports(self, client):
        """Test getting quarterly reports without filters."""
        response = client.get("/api/reports/quarterly")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        for row in data:
            for field in ["quarter", "total_orders", "total_revenue", "delivered_orders",
                          "avg_order_value", "fulfillment_rate"]:
                assert field in row

    def test_quarterly_reports_sorted_and_labelled(self, client):
        """Quarters are labelled Q{n}-{year} and returned in chronological order."""
        data = client.get("/api/reports/quarterly").json()
        labels = [row["quarter"] for row in data]

        assert labels == sorted(labels)
        for label in labels:
            assert label[0] == "Q" and label[1] in "1234" and label[2] == "-"

    def test_quarterly_totals_match_orders(self, client):
        """Total orders and revenue per quarter must match the raw orders."""
        orders = client.get("/api/orders").json()
        data = client.get("/api/reports/quarterly").json()

        assert sum(row["total_orders"] for row in data) == len(orders)

        for row in data:
            quarter_orders = [o for o in orders if _quarter_of(o["order_date"]) == row["quarter"]]
            assert row["total_orders"] == len(quarter_orders)
            assert abs(row["total_revenue"] - sum(o["total_value"] for o in quarter_orders)) < 0.01

    def test_quarterly_revenue_has_no_float_noise(self, client):
        """Revenue is rounded to cents (no values like 5233075.9399999995)."""
        data = client.get("/api/reports/quarterly").json()

        for row in data:
            assert row["total_revenue"] == round(row["total_revenue"], 2)

    def test_quarterly_derived_values(self, client):
        """Average order value and fulfillment rate are consistent with the totals."""
        data = client.get("/api/reports/quarterly").json()

        for row in data:
            assert abs(row["avg_order_value"] - row["total_revenue"] / row["total_orders"]) < 0.01
            expected_rate = row["delivered_orders"] / row["total_orders"] * 100
            assert abs(row["fulfillment_rate"] - expected_rate) < 0.05
            assert 0 <= row["fulfillment_rate"] <= 100

    def test_quarterly_filter_by_warehouse(self, client):
        """Filtering by warehouse only counts that warehouse's orders."""
        orders = client.get("/api/orders?warehouse=Tokyo").json()
        data = client.get("/api/reports/quarterly?warehouse=Tokyo").json()

        assert sum(row["total_orders"] for row in data) == len(orders)

    def test_quarterly_filter_by_category(self, client):
        """Filtering by category only counts that category's orders."""
        orders = client.get("/api/orders?category=Sensors").json()
        data = client.get("/api/reports/quarterly?category=sensors").json()

        assert sum(row["total_orders"] for row in data) == len(orders)

    def test_quarterly_filter_by_status(self, client):
        """Filtering by status: every counted order is delivered, so rate is 100%."""
        orders = client.get("/api/orders?status=delivered").json()
        data = client.get("/api/reports/quarterly?status=delivered").json()

        assert sum(row["total_orders"] for row in data) == len(orders)
        for row in data:
            assert row["fulfillment_rate"] == 100.0

    def test_quarterly_filter_by_month(self, client):
        """A single-month filter yields only the quarter containing that month."""
        orders = client.get("/api/orders?month=2025-05").json()
        data = client.get("/api/reports/quarterly?month=2025-05").json()

        assert [row["quarter"] for row in data] == ["Q2-2025"]
        assert data[0]["total_orders"] == len(orders)

    def test_quarterly_filter_by_quarter(self, client):
        """A quarter filter yields only that quarter."""
        data = client.get("/api/reports/quarterly?month=Q3-2025").json()

        assert [row["quarter"] for row in data] == ["Q3-2025"]

    def test_quarterly_multiple_filters(self, client):
        """All filters combine, matching /api/orders with the same filters."""
        query = "warehouse=London&category=Sensors&status=delivered&month=Q1-2025"
        orders = client.get(f"/api/orders?{query}").json()
        data = client.get(f"/api/reports/quarterly?{query}").json()

        assert sum(row["total_orders"] for row in data) == len(orders)

    def test_quarterly_all_values_mean_no_filter(self, client):
        """'all' is treated as no filter, consistent with the other endpoints."""
        unfiltered = client.get("/api/reports/quarterly").json()
        with_all = client.get(
            "/api/reports/quarterly?warehouse=all&category=all&status=all&month=all"
        ).json()

        assert with_all == unfiltered

    def test_quarterly_no_matching_orders(self, client):
        """A filter that matches nothing returns an empty list, not an error."""
        response = client.get("/api/reports/quarterly?warehouse=Nowhere")
        assert response.status_code == 200
        assert response.json() == []


class TestMonthlyTrendsEndpoint:
    """Test suite for the monthly trends endpoint."""

    def test_get_monthly_trends(self, client):
        """Test getting monthly trends without filters."""
        response = client.get("/api/reports/monthly-trends")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        for row in data:
            for field in ["month", "order_count", "revenue", "delivered_count"]:
                assert field in row

    def test_monthly_trends_sorted(self, client):
        """Months are YYYY-MM strings in chronological order."""
        data = client.get("/api/reports/monthly-trends").json()
        months = [row["month"] for row in data]

        assert months == sorted(months)
        for month in months:
            assert len(month) == 7 and month[4] == "-"

    def test_monthly_trends_match_orders(self, client):
        """Per-month counts and revenue match the raw orders."""
        orders = client.get("/api/orders").json()
        data = client.get("/api/reports/monthly-trends").json()

        assert sum(row["order_count"] for row in data) == len(orders)

        for row in data:
            month_orders = [o for o in orders if o["order_date"][:7] == row["month"]]
            assert row["order_count"] == len(month_orders)
            assert abs(row["revenue"] - sum(o["total_value"] for o in month_orders)) < 0.01

    def test_monthly_revenue_has_no_float_noise(self, client):
        """Revenue is rounded to cents."""
        data = client.get("/api/reports/monthly-trends").json()

        for row in data:
            assert row["revenue"] == round(row["revenue"], 2)

    def test_monthly_trends_filter_by_month(self, client):
        """A single-month filter yields exactly that month."""
        data = client.get("/api/reports/monthly-trends?month=2025-03").json()

        assert [row["month"] for row in data] == ["2025-03"]

    def test_monthly_trends_filter_by_quarter(self, client):
        """A quarter filter yields only that quarter's three months."""
        data = client.get("/api/reports/monthly-trends?month=Q4-2025").json()

        assert all(row["month"] in ("2025-10", "2025-11", "2025-12") for row in data)

    def test_monthly_trends_multiple_filters(self, client):
        """All filters combine, matching /api/orders with the same filters."""
        query = "warehouse=Tokyo&category=Actuators&status=shipped"
        orders = client.get(f"/api/orders?{query}").json()
        data = client.get(f"/api/reports/monthly-trends?{query}").json()

        assert sum(row["order_count"] for row in data) == len(orders)

    def test_monthly_trends_no_matching_orders(self, client):
        """A filter that matches nothing returns an empty list, not an error."""
        response = client.get("/api/reports/monthly-trends?category=Nonexistent")
        assert response.status_code == 200
        assert response.json() == []
