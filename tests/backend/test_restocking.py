"""
Tests for restocking API endpoints.
"""
import pytest

from mock_data import restock_orders


@pytest.fixture(autouse=True)
def clear_restock_orders():
    """Submitted orders live in module-level memory; reset around each test."""
    restock_orders.clear()
    yield
    restock_orders.clear()


class TestRestockRecommendations:
    """Test suite for the restocking recommendation endpoint."""

    def test_zero_budget_returns_no_items(self, client):
        """A zero budget recommends nothing but still reports the slider maximum."""
        response = client.get("/api/restocking/recommendations?budget=0")
        assert response.status_code == 200

        data = response.json()
        assert data["items"] == []
        assert data["total_cost"] == 0
        assert data["lead_time_days"] == 0
        assert data["max_budget"] > 0

    def test_recommendation_structure(self, client):
        """Test that recommended lines have the expected fields."""
        response = client.get("/api/restocking/recommendations?budget=5000")
        assert response.status_code == 200

        data = response.json()
        assert len(data["items"]) > 0
        for field in ["budget", "max_budget", "total_cost", "remaining_budget", "lead_time_days"]:
            assert field in data

        for line in data["items"]:
            for field in ["sku", "name", "warehouse", "quantity", "shortfall",
                          "unit_cost", "line_total", "lead_time_days", "is_partial"]:
                assert field in line

    def test_total_never_exceeds_budget(self, client):
        """Test that the spend stays within the budget at several levels."""
        for budget in [100, 1000, 7500, 20000, 50000]:
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget
            assert abs(data["remaining_budget"] - (budget - data["total_cost"])) < 0.01

    def test_line_totals_add_up(self, client):
        """Test that line totals match quantity times unit cost and sum to the total."""
        data = client.get("/api/restocking/recommendations?budget=12000").json()

        for line in data["items"]:
            assert abs(line["line_total"] - line["quantity"] * line["unit_cost"]) < 0.01
        assert abs(data["total_cost"] - sum(l["line_total"] for l in data["items"])) < 0.01

    def test_largest_shortfall_first(self, client):
        """Test that items are ordered by unmet demand, largest first."""
        data = client.get("/api/restocking/recommendations?budget=50000").json()

        shortfalls = [line["shortfall"] for line in data["items"]]
        assert shortfalls == sorted(shortfalls, reverse=True)

    def test_max_budget_covers_every_shortfall(self, client):
        """Test that the slider maximum funds every item in full."""
        max_budget = client.get("/api/restocking/recommendations?budget=0").json()["max_budget"]
        data = client.get(f"/api/restocking/recommendations?budget={max_budget}").json()

        assert len(data["items"]) > 0
        for line in data["items"]:
            assert line["quantity"] == line["shortfall"]
            assert line["is_partial"] is False

    def test_small_budget_gives_partial_quantity(self, client):
        """Test that a tight budget buys part of the top item."""
        data = client.get("/api/restocking/recommendations?budget=500").json()

        assert len(data["items"]) > 0
        assert data["items"][0]["is_partial"] is True
        assert data["items"][0]["quantity"] < data["items"][0]["shortfall"]

    def test_lead_time_is_slowest_line(self, client):
        """Test that order lead time equals the longest line lead time."""
        data = client.get("/api/restocking/recommendations?budget=50000").json()

        assert data["lead_time_days"] == max(l["lead_time_days"] for l in data["items"])

    def test_items_without_shortfall_excluded(self, client):
        """Test that SKUs already stocked above forecast are not recommended."""
        data = client.get("/api/restocking/recommendations?budget=50000").json()

        for line in data["items"]:
            assert line["shortfall"] > 0
            assert line["quantity_on_hand"] < line["forecasted_demand"]

    def test_negative_budget_rejected(self, client):
        """Test that a negative budget returns 400."""
        response = client.get("/api/restocking/recommendations?budget=-5")
        assert response.status_code == 400
        assert "detail" in response.json()


class TestRestockOrders:
    """Test suite for submitting and listing restocking orders."""

    def test_no_orders_initially(self, client):
        """Test that the submitted orders list starts empty."""
        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_place_order(self, client):
        """Test submitting an order from a budget."""
        response = client.post("/api/restocking/orders", json={"budget": 8000})
        assert response.status_code == 201

        order = response.json()
        assert order["id"] == "RST-0001"
        assert order["status"] == "Submitted"
        assert order["total_cost"] <= 8000
        assert order["lead_time_days"] > 0
        assert len(order["items"]) > 0
        assert "T" in order["submitted_at"]
        assert order["expected_delivery"] > order["submitted_at"]

    def test_order_matches_recommendation(self, client):
        """Test that the placed order equals the recommendation for the same budget."""
        recommendation = client.get("/api/restocking/recommendations?budget=8000").json()
        order = client.post("/api/restocking/orders", json={"budget": 8000}).json()

        assert order["total_cost"] == recommendation["total_cost"]
        assert order["lead_time_days"] == recommendation["lead_time_days"]
        assert [i["sku"] for i in order["items"]] == [i["sku"] for i in recommendation["items"]]

    def test_submitted_order_is_listed(self, client):
        """Test that a placed order appears in the orders list."""
        placed = client.post("/api/restocking/orders", json={"budget": 8000}).json()

        listed = client.get("/api/restocking/orders").json()
        assert len(listed) == 1
        assert listed[0]["id"] == placed["id"]

    def test_orders_listed_newest_first(self, client):
        """Test that orders are returned newest first with sequential IDs."""
        client.post("/api/restocking/orders", json={"budget": 3000})
        client.post("/api/restocking/orders", json={"budget": 6000})

        listed = client.get("/api/restocking/orders").json()
        assert [o["id"] for o in listed] == ["RST-0002", "RST-0001"]

    def test_zero_budget_rejected(self, client):
        """Test that a zero budget returns 400 and stores nothing."""
        response = client.post("/api/restocking/orders", json={"budget": 0})
        assert response.status_code == 400
        assert "detail" in response.json()
        assert client.get("/api/restocking/orders").json() == []

    def test_budget_too_low_for_any_item(self, client):
        """Test that a budget below the cheapest unit returns 400."""
        response = client.post("/api/restocking/orders", json={"budget": 1})
        assert response.status_code == 400
        assert "too low" in response.json()["detail"].lower()

    def test_missing_budget_rejected(self, client):
        """Test that a request without a budget fails validation."""
        response = client.post("/api/restocking/orders", json={})
        assert response.status_code == 422
