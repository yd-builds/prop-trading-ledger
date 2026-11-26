import pytest
from fastapi.testclient import TestClient

import db
from api import app

client = TestClient(app)

@pytest.fixture(autouse=True)
def clean_db():
    _wipe()
    yield
    _wipe()

def _wipe():
    with db.get_connection() as conn:
        conn.execute("DELETE FROM users WHERE username LIKE 'test\\_%'")

def auth_headers(username="test_user"):
    client.post("/auth/register", json={"username": username, "password": "password123"})
    response = client.post("/auth/login", json={"username": username, "password": "password123"})
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_regular_success():
    response = client.post(
        "/auth/register",
        json={"username": "test_register_ok", "password": "password123"},
    )
    assert response.status_code == 201
    assert response.json()["username"] == "test_register_ok"
    assert "password" not in response.json()

def test_register_duplicate_username():
    body = {"username": "test_duplicate", "password": "password123"}
    client.post("/auth/register", json=body)
    response = client.post("/auth/register", json=body)
    assert response.status_code == 409

def test_login_success():
    client.post("/auth/register", json={"username": "test_login", "password": "password123"})
    response = client.post("/auth/login", json={"username": "test_login", "password": "password123"})
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_wrong_password():
    client.post("/auth/register", json={"username": "test_login", "password": "password123"})
    response = client.post("/auth/login", json={"username": "test_login", "password": "wrongpassword"})
    assert response.status_code == 401

SESSION_BODY = {
    "trade_date": "2026-11-20",
    "pair": "EURUSD",
    "duration_minutes": 30,
    "risk_pct": "0.5",
    "net_pnl": "-120.50",
}


def test_create_session_success():
    response = client.post("/sessions", json=SESSION_BODY, headers=auth_headers())
    assert response.status_code == 201
    assert response.json()["pair"] == "EURUSD"


def test_create_session_without_token():
    response = client.post("/sessions", json=SESSION_BODY)
    assert response.status_code == 401

def test_list_sessions_only_own():
    headers_a = auth_headers("test_alice")
    headers_b = auth_headers("test_bob")
    client.post("/sessions", json=SESSION_BODY, headers=headers_a)

    response_a = client.get("/sessions", headers=headers_a)
    response_b = client.get("/sessions", headers=headers_b)

    assert len(response_a.json()) == 1
    assert len(response_b.json()) == 0


def test_get_session_success():
    headers = auth_headers()
    created = client.post("/sessions", json=SESSION_BODY, headers=headers)
    session_id = created.json()["id"]

    response = client.get(f"/sessions/{session_id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["id"] == session_id


def test_get_session_not_found():
    response = client.get("/sessions/99999", headers=auth_headers())
    assert response.status_code == 404


def test_get_other_users_session_is_404():
    headers_a = auth_headers("test_alice")
    headers_b = auth_headers("test_bob")
    created = client.post("/sessions", json=SESSION_BODY, headers=headers_a)
    session_id = created.json()["id"]

    response = client.get(f"/sessions/{session_id}", headers=headers_b)
    assert response.status_code == 404

def test_summary_with_sessions():
    headers = auth_headers()
    client.post("/sessions", json=SESSION_BODY, headers=headers)
    winning = {**SESSION_BODY, "net_pnl": "50"}
    client.post("/sessions", json=winning, headers=headers)

    response = client.get("/summary/net-pnl", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["session_count"] == 2
    assert data["total_net_pnl"] == "-70.50"
    assert data["win_rate_pct"] == "50.00"


def test_summary_no_sessions():
    response = client.get("/summary/net-pnl", headers=auth_headers())
    assert response.status_code == 200
    data = response.json()
    assert data["session_count"] == 0
    assert data["total_net_pnl"] == "0"
    assert data["win_rate_pct"] == "0"


def test_summary_without_token():
    response = client.get("/summary/net-pnl")
    assert response.status_code == 401

def test_create_session_invalid_data():
    bad = {**SESSION_BODY, "duration_minutes": 0}
    response = client.post("/sessions", json=bad, headers=auth_headers())
    assert response.status_code == 422


def test_invalid_token_is_401():
    response = client.get("/sessions", headers={"Authorization": "Bearer garbage"})
    assert response.status_code == 401

