"""
Tests for report API endpoints (quarterly performance and monthly trends).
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

        for quarter in data:
            for field in ["quarter", "total_orders", "total_revenue",
                          "delivered_orders", "avg_order_value", "fulfillment_rate"]:
                assert field in quarter

    def test_quarters_sorted(self, client):
        """Test that quarters come back in order."""
        quarters = [q["quarter"] for q in client.get("/api/reports/quarterly").json()]
        assert quarters == sorted(quarters)

    def test_unfiltered_totals_match_orders(self, client):
        """Test that quarterly totals add up to the full orders list."""
        orders = client.get("/api/orders").json()
        quarterly = client.get("/api/reports/quarterly").json()

        assert sum(q["total_orders"] for q in quarterly) == len(orders)
        assert abs(sum(q["total_revenue"] for q in quarterly)
                   - sum(o["total_value"] for o in orders)) < 0.01

    def test_fulfillment_rate_calculation(self, client):
        """Test that fulfillment rate is delivered / total as a percentage."""
        for q in client.get("/api/reports/quarterly").json():
            expected = round(q["delivered_orders"] / q["total_orders"] * 100, 1)
            assert q["fulfillment_rate"] == expected

    def test_filter_by_warehouse(self, client):
        """Test that the warehouse filter matches /api/orders for that warehouse."""
        orders = client.get("/api/orders?warehouse=Tokyo").json()
        quarterly = client.get("/api/reports/quarterly?warehouse=Tokyo").json()

        assert 0 < sum(q["total_orders"] for q in quarterly) == len(orders)

    def test_filter_by_category(self, client):
        """Test that the category filter is applied (case-insensitive like orders)."""
        orders = client.get("/api/orders?category=sensors").json()
        quarterly = client.get("/api/reports/quarterly?category=sensors").json()

        assert 0 < sum(q["total_orders"] for q in quarterly) == len(orders)

    def test_filter_by_status(self, client):
        """Test that the status filter is applied."""
        orders = client.get("/api/orders?status=Delivered").json()
        quarterly = client.get("/api/reports/quarterly?status=Delivered").json()

        assert sum(q["total_orders"] for q in quarterly) == len(orders)
        # Everything left is delivered, so the rate is 100% in every quarter
        assert all(q["fulfillment_rate"] == 100.0 for q in quarterly)

    def test_filter_by_month(self, client):
        """Test that a single month narrows the report to that month's quarter."""
        orders = client.get("/api/orders?month=2025-02").json()
        quarterly = client.get("/api/reports/quarterly?month=2025-02").json()

        assert [q["quarter"] for q in quarterly] == ["Q1-2025"]
        assert quarterly[0]["total_orders"] == len(orders)

    def test_filter_by_quarter(self, client):
        """Test that a quarter value is accepted like it is for orders."""
        quarterly = client.get("/api/reports/quarterly?month=Q3-2025").json()
        assert [q["quarter"] for q in quarterly] == ["Q3-2025"]

    def test_multiple_filters(self, client):
        """Test that all filters combine."""
        orders = client.get("/api/orders?warehouse=London&category=sensors&status=Shipped").json()
        quarterly = client.get(
            "/api/reports/quarterly?warehouse=London&category=sensors&status=Shipped"
        ).json()

        assert sum(q["total_orders"] for q in quarterly) == len(orders)

    def test_all_value_means_no_filter(self, client):
        """Test that 'all' behaves the same as no filter."""
        assert (client.get("/api/reports/quarterly?warehouse=all&category=all&status=all&month=all").json()
                == client.get("/api/reports/quarterly").json())

    def test_no_matching_orders_returns_empty_list(self, client):
        """Test that filters matching nothing give an empty list, not an error."""
        response = client.get("/api/reports/quarterly?warehouse=Nowhere")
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

        for month in data:
            for field in ["month", "order_count", "revenue", "delivered_count"]:
                assert field in month

    def test_months_sorted(self, client):
        """Test that months come back in order."""
        months = [m["month"] for m in client.get("/api/reports/monthly-trends").json()]
        assert months == sorted(months)

    def test_unfiltered_totals_match_orders(self, client):
        """Test that monthly totals add up to the full orders list."""
        orders = client.get("/api/orders").json()
        monthly = client.get("/api/reports/monthly-trends").json()

        assert sum(m["order_count"] for m in monthly) == len(orders)
        assert abs(sum(m["revenue"] for m in monthly)
                   - sum(o["total_value"] for o in orders)) < 0.01

    def test_filter_by_warehouse(self, client):
        """Test that the warehouse filter matches /api/orders for that warehouse."""
        orders = client.get("/api/orders?warehouse=San Francisco").json()
        monthly = client.get("/api/reports/monthly-trends?warehouse=San Francisco").json()

        assert 0 < sum(m["order_count"] for m in monthly) == len(orders)

    def test_filter_by_month(self, client):
        """Test that a single month returns only that month."""
        orders = client.get("/api/orders?month=2025-05").json()
        monthly = client.get("/api/reports/monthly-trends?month=2025-05").json()

        assert [m["month"] for m in monthly] == ["2025-05"]
        assert monthly[0]["order_count"] == len(orders)

    def test_filter_by_quarter(self, client):
        """Test that a quarter value returns that quarter's months."""
        monthly = client.get("/api/reports/monthly-trends?month=Q2-2025").json()
        assert {m["month"] for m in monthly} <= {"2025-04", "2025-05", "2025-06"}
        assert len(monthly) > 0

    def test_filter_by_status_and_category(self, client):
        """Test that status and category filters combine."""
        orders = client.get("/api/orders?status=Delivered&category=sensors").json()
        monthly = client.get("/api/reports/monthly-trends?status=Delivered&category=sensors").json()

        assert sum(m["order_count"] for m in monthly) == len(orders)
        assert all(m["delivered_count"] == m["order_count"] for m in monthly)

    def test_no_matching_orders_returns_empty_list(self, client):
        """Test that filters matching nothing give an empty list, not an error."""
        response = client.get("/api/reports/monthly-trends?warehouse=Nowhere")
        assert response.status_code == 200
        assert response.json() == []

    def test_quarterly_and_monthly_agree(self, client):
        """Test that both endpoints report the same totals for the same filter."""
        query = "?warehouse=Tokyo&status=Delivered"
        quarterly = client.get(f"/api/reports/quarterly{query}").json()
        monthly = client.get(f"/api/reports/monthly-trends{query}").json()

        assert sum(q["total_orders"] for q in quarterly) == sum(m["order_count"] for m in monthly)
        assert abs(sum(q["total_revenue"] for q in quarterly)
                   - sum(m["revenue"] for m in monthly)) < 0.01
