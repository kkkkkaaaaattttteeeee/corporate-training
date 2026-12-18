import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import engine, get_db
from app.main import app

API = "/api/v1/training-requests"


@pytest.fixture
def client(monkeypatch):
    with engine.connect() as conn:
        transaction = conn.begin()

        def override_db():
            with Session(bind=conn, join_transaction_mode="create_savepoint") as db:
                yield db

        monkeypatch.setitem(app.dependency_overrides, get_db, override_db)

        try:
            with TestClient(app) as test_client:
                yield test_client
        finally:
            transaction.rollback()


@pytest.fixture
def draft(client):
    response = client.post(
        API,
        headers={"X-Role": "manager", "X-Actor": "Test Manager"},
        json={
            "employee_name": "Иванов Иван",
            "course_name": "Анализ данных",
            "training_center": "НГТУ",
            "course_cost": 25000,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def action(client, item, name, role, expected=200, **data):
    response = client.post(
        f"{API}/{item['id']}/actions/{name}",
        headers={"X-Role": role, "X-Actor": f"Test {role}"},
        json=data,
    )
    assert response.status_code == expected, response.text
    return response.json()


def history(client, item):
    response = client.get(f"{API}/{item['id']}/history")
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture
def approval(client, draft):
    action(client, draft, "submit", "manager")

    item = action(
        client, draft, "propose_dates", "hr",
        start_date="2027-03-10", end_date="2027-03-20",
    )
    assert item["status"] == "on_approval"
    return item


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200, response.text
    assert response.json() == {"status": "ok", "db": "ok"}


def test_create_request(client, draft):
    assert draft["status"] == "draft"
    assert draft["number"].startswith("TR-")

    record, = history(client, draft)

    assert record["action"] == "create"
    assert record["from_status"] is None
    assert record["to_status"] == "draft"
    assert record["actor_role"] == "manager"


def test_submit_request(client, draft):
    item = action(client, draft, "submit", "manager", comment="На проверку")

    assert item["status"] == "on_review"
    assert history(client, draft)[-1]["comment"] == "На проверку"


def test_invalid_action(client, draft):
    error = action(client, draft, "confirm_enrollment", "training_center", 409)

    assert error["error"] == "invalid_action"
    assert len(history(client, draft)) == 1


def test_forbidden_action(client, draft):
    action(client, draft, "submit", "employee", 403)

    assert client.get(f"{API}/{draft['id']}").json()["status"] == "draft"
    assert len(history(client, draft)) == 1


def test_parallel_approval(client, approval):
    item = action(client, approval, "set_budget", "hr", available_budget=50000)
    assert item["status"] == "on_approval"

    item = action(client, approval, "confirm_dates", "employee")
    assert item["status"] == "checked"
    assert item["dates_confirmed"] is True


def test_insufficient_budget(client, approval):
    item = action(client, approval, "confirm_dates", "employee")
    assert item["status"] == "on_approval"

    item = action(client, approval, "set_budget", "hr", available_budget=10000)
    assert item["status"] == "checked"

    action(client, item, "send_request", "system", 422)

    assert action(client, item, "reject", "system")["status"] == "rejected"


def test_response_overdue(client, approval):
    action(client, approval, "set_budget", "hr", available_budget=25000)
    action(client, approval, "confirm_dates", "employee")

    item = action(client, approval, "send_request", "system")
    assert item["status"] == "awaiting_response"

    item = action(client, item, "expire", "system")
    assert item["status"] == "response_overdue"

    item = action(client, item, "retry", "hr")
    assert item["status"] == "awaiting_response"


def test_filter_by_status(client, draft):
    response = client.get(API, params={"status": "draft"})

    assert response.status_code == 400, response.text

    items = response.json()["items"]
    assert draft["id"] in {item["id"] for item in items}
    assert all(item["status"] == "draft" for item in items)
