"""Tests for authentication endpoints."""


def test_register_success(client):
    response = client.post(
        "/api/auth/register",
        json={"username": "newuser", "password": "securepass", "email": "new@example.com"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["username"] == "newuser"
    assert data["email"] == "new@example.com"
    assert "id" in data


def test_register_duplicate_username(client):
    client.post(
        "/api/auth/register",
        json={"username": "dupuser", "password": "pass123456", "email": "dup1@example.com"},
    )
    response = client.post(
        "/api/auth/register",
        json={"username": "dupuser", "password": "pass123456", "email": "dup2@example.com"},
    )
    assert response.status_code == 400


def test_login_success(client):
    client.post(
        "/api/auth/register",
        json={"username": "loginuser", "password": "loginpass", "email": "login@example.com"},
    )
    response = client.post(
        "/api/auth/login",
        data={"username": "loginuser", "password": "loginpass"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password(client):
    client.post(
        "/api/auth/register",
        json={"username": "wrongpw", "password": "correctpass", "email": "wp@example.com"},
    )
    response = client.post(
        "/api/auth/login",
        data={"username": "wrongpw", "password": "wrongpass"},
    )
    assert response.status_code == 401


def test_protected_endpoint_without_token(client):
    response = client.get("/api/tasks/")
    assert response.status_code == 401
