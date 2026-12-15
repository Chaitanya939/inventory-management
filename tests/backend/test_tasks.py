"""
Tests for tasks API endpoints.
"""
import pytest

from mock_data import tasks


@pytest.fixture(autouse=True)
def clear_tasks():
    """Tasks live in module-level memory; reset around each test."""
    tasks.clear()
    yield
    tasks.clear()


def make_task(client, **overrides):
    """Create a task through the API and return the response."""
    payload = {"title": "Reorder gaskets", "priority": "high", "dueDate": "2026-01-15"}
    payload.update(overrides)
    return client.post("/api/tasks", json=payload)


class TestTasksEndpoints:
    """Test suite for the tasks endpoints."""

    def test_get_tasks_empty(self, client):
        """Test that no tasks exist before any are created."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_task(self, client):
        """Test creating a task returns it as pending with an id."""
        response = make_task(client)
        assert response.status_code == 201

        task = response.json()
        assert task["id"]
        assert task["title"] == "Reorder gaskets"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2026-01-15"
        assert task["status"] == "pending"

    def test_task_structure(self, client):
        """Test that tasks expose the fields the client expects."""
        make_task(client)
        task = client.get("/api/tasks").json()[0]
        for field in ["id", "title", "priority", "dueDate", "status"]:
            assert field in task

    def test_create_task_trims_title_and_normalizes_priority(self, client):
        """Test that surrounding whitespace and priority case are cleaned up."""
        task = make_task(client, title="  Call supplier  ", priority="HIGH").json()
        assert task["title"] == "Call supplier"
        assert task["priority"] == "high"

    def test_tasks_returned_newest_first(self, client):
        """Test that the list is newest first, matching how the client prepends."""
        make_task(client, title="first")
        make_task(client, title="second")
        titles = [t["title"] for t in client.get("/api/tasks").json()]
        assert titles == ["second", "first"]

    def test_task_ids_are_unique_after_delete(self, client):
        """Test that deleting a task never causes a later task to reuse an id."""
        first = make_task(client, title="first").json()
        second = make_task(client, title="second").json()
        client.delete(f"/api/tasks/{first['id']}")
        third = make_task(client, title="third").json()

        assert third["id"] not in (first["id"], second["id"])

    def test_create_task_empty_title(self, client):
        """Test that a blank title is rejected."""
        response = make_task(client, title="   ")
        assert response.status_code == 400
        assert "title" in response.json()["detail"]

    def test_create_task_invalid_priority(self, client):
        """Test that an unknown priority is rejected."""
        response = make_task(client, priority="urgent")
        assert response.status_code == 400
        assert "priority" in response.json()["detail"]

    def test_create_task_invalid_due_date(self, client):
        """Test that a malformed due date is rejected."""
        response = make_task(client, dueDate="next tuesday")
        assert response.status_code == 400
        assert "dueDate" in response.json()["detail"]

    def test_create_task_missing_field(self, client):
        """Test that a missing required field fails Pydantic validation."""
        response = client.post("/api/tasks", json={"title": "No due date"})
        assert response.status_code == 422

    def test_toggle_task(self, client):
        """Test that toggling flips pending to completed and back."""
        task_id = make_task(client).json()["id"]

        completed = client.patch(f"/api/tasks/{task_id}")
        assert completed.status_code == 200
        assert completed.json()["status"] == "completed"

        pending = client.patch(f"/api/tasks/{task_id}")
        assert pending.json()["status"] == "pending"

    def test_toggle_persists(self, client):
        """Test that a toggle is visible in the next list call."""
        task_id = make_task(client).json()["id"]
        client.patch(f"/api/tasks/{task_id}")
        assert client.get("/api/tasks").json()[0]["status"] == "completed"

    def test_toggle_nonexistent_task(self, client):
        """Test toggling a task that doesn't exist."""
        response = client.patch("/api/tasks/nonexistent-task-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_delete_task(self, client):
        """Test deleting a task removes it from the list."""
        task_id = make_task(client).json()["id"]

        response = client.delete(f"/api/tasks/{task_id}")
        assert response.status_code == 200
        assert client.get("/api/tasks").json() == []

    def test_delete_nonexistent_task(self, client):
        """Test deleting a task that doesn't exist."""
        response = client.delete("/api/tasks/nonexistent-task-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_delete_twice(self, client):
        """Test that a second delete of the same task is a 404, not a crash."""
        task_id = make_task(client).json()["id"]
        client.delete(f"/api/tasks/{task_id}")
        assert client.delete(f"/api/tasks/{task_id}").status_code == 404
