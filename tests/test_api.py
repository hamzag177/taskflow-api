"""Tests for TaskFlow API."""
import pytest
from app import create_app
from taskflow.config import TestConfig
from taskflow.database import db


@pytest.fixture
def client():
    app = create_app(TestConfig)
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            yield client
            db.drop_all()


def register_user(client, username="alice", email="alice@test.com", password="secret123"):
    return client.post("/api/auth/register", json={
        "username": username, "email": email, "password": password
    })


def auth_header(client):
    rv = register_user(client)
    token = rv.get_json()["token"]
    return {"Authorization": f"Bearer {token}"}


# Auth tests

def test_register_creates_user(client):
    rv = register_user(client)
    assert rv.status_code == 201
    body = rv.get_json()
    assert "token" in body
    assert body["user"]["username"] == "alice"


def test_register_rejects_short_password(client):
    rv = client.post("/api/auth/register", json={
        "username": "bob", "email": "bob@test.com", "password": "123"
    })
    assert rv.status_code == 400


def test_register_rejects_duplicate_username(client):
    register_user(client)
    rv = register_user(client, email="other@test.com")
    assert rv.status_code == 409


def test_login_with_valid_credentials(client):
    register_user(client)
    rv = client.post("/api/auth/login", json={
        "username": "alice", "password": "secret123"
    })
    assert rv.status_code == 200
    assert "token" in rv.get_json()


def test_login_rejects_bad_password(client):
    register_user(client)
    rv = client.post("/api/auth/login", json={
        "username": "alice", "password": "wrong"
    })
    assert rv.status_code == 401


# Task CRUD tests

def test_create_task(client):
    headers = auth_header(client)
    rv = client.post("/api/tasks", headers=headers, json={
        "title": "Write tests", "priority": "high"
    })
    assert rv.status_code == 201
    task = rv.get_json()
    assert task["title"] == "Write tests"
    assert task["priority"] == "high"
    assert task["status"] == "pending"


def test_create_task_requires_title(client):
    headers = auth_header(client)
    rv = client.post("/api/tasks", headers=headers, json={})
    assert rv.status_code == 400


def test_create_task_validates_priority(client):
    headers = auth_header(client)
    rv = client.post("/api/tasks", headers=headers, json={
        "title": "Test", "priority": "urgent"
    })
    assert rv.status_code == 400


def test_list_tasks(client):
    headers = auth_header(client)
    client.post("/api/tasks", headers=headers, json={"title": "One"})
    client.post("/api/tasks", headers=headers, json={"title": "Two"})

    rv = client.get("/api/tasks", headers=headers)
    assert rv.status_code == 200
    assert len(rv.get_json()) == 2


def test_list_tasks_filters_by_status(client):
    headers = auth_header(client)
    client.post("/api/tasks", headers=headers, json={"title": "Done", "status": "completed"})
    client.post("/api/tasks", headers=headers, json={"title": "Pending"})

    rv = client.get("/api/tasks?status=completed", headers=headers)
    assert rv.status_code == 200
    body = rv.get_json()
    assert len(body) == 1
    assert body[0]["title"] == "Done"


def test_update_task(client):
    headers = auth_header(client)
    created = client.post("/api/tasks", headers=headers, json={"title": "Old"}).get_json()

    rv = client.patch(f"/api/tasks/{created['id']}", headers=headers, json={
        "title": "New", "status": "completed"
    })
    assert rv.status_code == 200
    updated = rv.get_json()
    assert updated["title"] == "New"
    assert updated["status"] == "completed"


def test_delete_task(client):
    headers = auth_header(client)
    created = client.post("/api/tasks", headers=headers, json={"title": "Delete me"}).get_json()

    rv = client.delete(f"/api/tasks/{created['id']}", headers=headers)
    assert rv.status_code == 200

    rv = client.get(f"/api/tasks/{created['id']}", headers=headers)
    assert rv.status_code == 404


def test_users_cannot_access_others_tasks(client):
    # Alice creates a task
    alice_headers = auth_header(client)
    task = client.post("/api/tasks", headers=alice_headers, json={"title": "Private"}).get_json()

    # Bob tries to access it
    register_user(client, username="bob", email="bob@test.com")
    bob_login = client.post("/api/auth/login", json={"username": "bob", "password": "secret123"})
    bob_token = bob_login.get_json()["token"]
    bob_headers = {"Authorization": f"Bearer {bob_token}"}

    rv = client.get(f"/api/tasks/{task['id']}", headers=bob_headers)
    assert rv.status_code == 404


def test_unauthenticated_request_rejected(client):
    rv = client.get("/api/tasks")
    assert rv.status_code == 401


def test_stats(client):
    headers = auth_header(client)
    client.post("/api/tasks", headers=headers, json={"title": "A", "status": "completed"})
    client.post("/api/tasks", headers=headers, json={"title": "B", "status": "completed"})
    client.post("/api/tasks", headers=headers, json={"title": "C", "status": "pending"})

    rv = client.get("/api/tasks/stats", headers=headers)
    assert rv.status_code == 200
    stats = rv.get_json()
    assert stats["total"] == 3
    assert stats["completion_rate"] == pytest.approx(66.7)
    assert stats["by_status"]["completed"] == 2
