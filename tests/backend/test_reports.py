"""
Tests for the reports endpoints (quarterly and monthly trends).
"""
import pytest


class TestQuarterlyReports:
    """Test suite for /api/reports/quarterly."""

    def test_unfiltered_matches_orders(self, client):
        orders = client.get("/api/orders").json()
        data = client.get("/api/reports/quarterly").json()

        assert [q["quarter"] for q in data] == ["Q1-2025", "Q2-2025", "Q3-2025", "Q4-2025"]
        assert sum(q["total_orders"] for q in data) == len(orders)
        assert sum(q["total_revenue"] for q in data) == pytest.approx(
            sum(o["total_value"] for o in orders), abs=0.01
        )

    def test_fulfillment_rate_in_range(self, client):
        for q in client.get("/api/reports/quarterly").json():
            assert 0 <= q["fulfillment_rate"] <= 100

    @pytest.mark.parametrize("params", [
        {"warehouse": "San Francisco"},
        {"category": "Sensors"},
        {"status": "Delivered"},
        {"warehouse": "Tokyo", "category": "Sensors"},
    ])
    def test_filters_match_orders_endpoint(self, client, params):
        orders = client.get("/api/orders", params=params).json()
        data = client.get("/api/reports/quarterly", params=params).json()

        assert sum(q["total_orders"] for q in data) == len(orders)

    def test_month_filter_limits_to_that_quarter(self, client):
        orders = client.get("/api/orders", params={"month": "2025-01"}).json()
        data = client.get("/api/reports/quarterly", params={"month": "2025-01"}).json()

        assert [q["quarter"] for q in data] == ["Q1-2025"]
        assert data[0]["total_orders"] == len(orders)

    def test_no_matching_orders_returns_zeroed_rows(self, client):
        data = client.get(
            "/api/reports/quarterly",
            params={"warehouse": "San Francisco", "status": "Nonexistent"}
        ).json()

        assert len(data) == 4
        for q in data:
            assert q["total_orders"] == 0
            assert q["total_revenue"] == 0
            assert q["fulfillment_rate"] == 0


class TestMonthlyTrends:
    """Test suite for /api/reports/monthly-trends."""

    def test_unfiltered_returns_all_twelve_months(self, client):
        data = client.get("/api/reports/monthly-trends").json()
        orders = client.get("/api/orders").json()

        assert [m["month"] for m in data] == [f"2025-{n:02d}" for n in range(1, 13)]
        assert sum(m["order_count"] for m in data) == len(orders)

    def test_revenue_is_rounded_to_cents(self, client):
        for m in client.get("/api/reports/monthly-trends").json():
            assert m["revenue"] == round(m["revenue"], 2)

    def test_month_filter(self, client):
        orders = client.get("/api/orders", params={"month": "2025-02"}).json()
        data = client.get("/api/reports/monthly-trends", params={"month": "2025-02"}).json()

        assert len(data) == 1
        assert data[0]["month"] == "2025-02"
        assert data[0]["order_count"] == len(orders)

    def test_quarter_filter(self, client):
        data = client.get("/api/reports/monthly-trends", params={"month": "Q2-2025"}).json()

        assert [m["month"] for m in data] == ["2025-04", "2025-05", "2025-06"]

    def test_warehouse_filter(self, client):
        orders = client.get("/api/orders", params={"warehouse": "London"}).json()
        data = client.get("/api/reports/monthly-trends", params={"warehouse": "London"}).json()

        assert sum(m["order_count"] for m in data) == len(orders)
