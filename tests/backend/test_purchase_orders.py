"""
Tests for purchase order API endpoints.
"""
import pytest

from mock_data import purchase_orders


@pytest.fixture(autouse=True)
def reset_purchase_orders():
    """Purchase orders live in module-level memory; restore the original contents around each test."""
    original = list(purchase_orders)
    purchase_orders.clear()
    yield
    purchase_orders.clear()
    purchase_orders.extend(original)


def first_backlog_id(client):
    """Return the id of a real backlog item."""
    return client.get("/api/backlog").json()[0]["id"]


def make_po(client, backlog_item_id, **overrides):
    """Create a purchase order through the API and return the response."""
    payload = {
        "backlog_item_id": backlog_item_id,
        "supplier_name": "Acme Supply Co",
        "quantity": 350,
        "unit_cost": 21.4,
        "expected_delivery_date": "2026-01-20",
        "notes": "Rush order",
    }
    payload.update(overrides)
    return client.post("/api/purchase-orders", json=payload)


class TestPurchaseOrderEndpoints:
    """Test suite for the purchase order endpoints."""

    def test_create_purchase_order(self, client):
        """Test creating a purchase order returns it as submitted."""
        backlog_id = first_backlog_id(client)
        response = make_po(client, backlog_id)
        assert response.status_code == 201

        po = response.json()
        assert po["id"].startswith("PO-")
        assert po["backlog_item_id"] == backlog_id
        assert po["supplier_name"] == "Acme Supply Co"
        assert po["quantity"] == 350
        assert po["unit_cost"] == 21.4
        assert po["expected_delivery_date"] == "2026-01-20"
        assert po["status"] == "Submitted"
        assert po["notes"] == "Rush order"

    def test_purchase_order_structure(self, client):
        """Test that the purchase order has every field the model declares."""
        po = make_po(client, first_backlog_id(client)).json()
        for field in ["id", "backlog_item_id", "supplier_name", "quantity",
                      "unit_cost", "expected_delivery_date", "status", "created_date", "notes"]:
            assert field in po
        # Created date is an ISO date
        assert len(po["created_date"]) == 10 and po["created_date"][4] == "-"

    def test_notes_are_optional(self, client):
        """Test that notes can be omitted."""
        backlog_id = first_backlog_id(client)
        response = client.post("/api/purchase-orders", json={
            "backlog_item_id": backlog_id,
            "supplier_name": "Acme Supply Co",
            "quantity": 10,
            "unit_cost": 5,
            "expected_delivery_date": "2026-01-20",
        })
        assert response.status_code == 201
        assert response.json()["notes"] is None

    def test_get_purchase_order_by_backlog_item(self, client):
        """Test fetching the purchase order raised for a backlog item."""
        backlog_id = first_backlog_id(client)
        created = make_po(client, backlog_id).json()

        response = client.get(f"/api/purchase-orders/{backlog_id}")
        assert response.status_code == 200
        assert response.json()["id"] == created["id"]

    def test_get_purchase_order_none_exists(self, client):
        """Test that a backlog item without a purchase order returns 404."""
        response = client.get(f"/api/purchase-orders/{first_backlog_id(client)}")
        assert response.status_code == 404
        assert "purchase order" in response.json()["detail"].lower()

    def test_backlog_flag_updates_after_create(self, client):
        """Test that /api/backlog reports has_purchase_order only for the ordered item."""
        backlog = client.get("/api/backlog").json()
        assert all(item["has_purchase_order"] is False for item in backlog)

        make_po(client, backlog[0]["id"])

        updated = client.get("/api/backlog").json()
        assert updated[0]["has_purchase_order"] is True
        assert all(item["has_purchase_order"] is False for item in updated[1:])

    def test_purchase_order_ids_are_unique(self, client):
        """Test that different backlog items get different purchase order ids."""
        backlog = client.get("/api/backlog").json()
        first = make_po(client, backlog[0]["id"]).json()
        second = make_po(client, backlog[1]["id"]).json()
        assert first["id"] != second["id"]

    def test_duplicate_purchase_order_rejected(self, client):
        """Test that a backlog item can only have one purchase order."""
        backlog_id = first_backlog_id(client)
        assert make_po(client, backlog_id).status_code == 201

        response = make_po(client, backlog_id)
        assert response.status_code == 409
        assert "already" in response.json()["detail"].lower()

    def test_create_for_nonexistent_backlog_item(self, client):
        """Test that an unknown backlog item returns 404."""
        response = make_po(client, "nonexistent-backlog-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.parametrize("overrides,field", [
        ({"supplier_name": "   "}, "supplier_name"),
        ({"quantity": 0}, "quantity"),
        ({"quantity": -5}, "quantity"),
        ({"unit_cost": -1}, "unit_cost"),
        ({"expected_delivery_date": "soon"}, "expected_delivery_date"),
    ])
    def test_invalid_input_rejected(self, client, overrides, field):
        """Test that bad input is rejected with a 400 naming the field."""
        response = make_po(client, first_backlog_id(client), **overrides)
        assert response.status_code == 400
        assert field in response.json()["detail"]

    def test_rejected_request_creates_nothing(self, client):
        """Test that a rejected request leaves no purchase order behind."""
        backlog_id = first_backlog_id(client)
        make_po(client, backlog_id, quantity=0)
        assert client.get(f"/api/purchase-orders/{backlog_id}").status_code == 404

    def test_missing_required_field(self, client):
        """Test that a missing required field fails Pydantic validation."""
        response = client.post("/api/purchase-orders", json={"backlog_item_id": first_backlog_id(client)})
        assert response.status_code == 422
