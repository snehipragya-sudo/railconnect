
from datetime import datetime, timedelta, timezone

from sqlmodel import Session, select

from app.core.config import settings
from app.models.password_reset_token import PasswordResetToken


def test_register_user_successfully(client):
    response = client.post(
        "/users/register",
        json={
            "full_name": "Test Passenger",
            "email": "passenger@example.com",
            "password": "StrongPass123",
        },
    )

    assert response.status_code == 201

    data = response.json()
    assert data["full_name"] == "Test Passenger"
    assert data["email"] == "passenger@example.com"
    assert data["role"] == "PASSENGER"
    assert data["is_active"] is True
    assert "hashed_password" not in data
    assert "password" not in data

def test_register_user_cannot_assign_admin_role(client):
    response = client.post(
        "/users/register",
        json={
            "full_name": "Role Test",
            "email": "role-test@example.com",
            "password": "StrongPass123",
            "role": "ADMIN",
        },
    )

    assert response.status_code == 201
    assert response.json()["role"] == "PASSENGER"

def test_register_duplicate_email(client):
    payload = {
        "full_name": "Test Passenger",
        "email": "passenger@example.com",
        "password": "StrongPass123",
    }

    first_response = client.post("/users/register", json=payload)
    second_response = client.post("/users/register", json=payload)

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert second_response.json()["detail"] == "Email is already registered"


def test_login_successfully(client):
    client.post(
        "/users/register",
        json={
            "full_name": "Test Passenger",
            "email": "passenger@example.com",
            "password": "StrongPass123",
        },
    )

    response = client.post(
        "/users/login",
        json={
            "email": "passenger@example.com",
            "password": "StrongPass123",
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert data["token_type"] == "bearer"
    assert isinstance(data["access_token"], str)
    assert len(data["access_token"]) > 0


def test_login_with_wrong_password(client):
    client.post(
        "/users/register",
        json={
            "full_name": "Test Passenger",
            "email": "passenger@example.com",
            "password": "StrongPass123",
        },
    )

    response = client.post(
        "/users/login",
        json={
            "email": "passenger@example.com",
            "password": "WrongPass123",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


def test_profile_requires_authentication(client):
    response = client.get("/users/me")

    assert response.status_code == 401
    assert response.json()["detail"] == "Authentication required"


def test_authenticated_user_can_access_profile(client):
    client.post(
        "/users/register",
        json={
            "full_name": "Test Passenger",
            "email": "passenger@example.com",
            "password": "StrongPass123",
        },
    )

    login_response = client.post(
        "/users/login",
        json={
            "email": "passenger@example.com",
            "password": "StrongPass123",
        },
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["email"] == "passenger@example.com"
    assert response.json()["full_name"] == "Test Passenger"


def test_profile_rejects_invalid_token(client):
    response = client.get(
        "/users/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired token"


def test_logout_successfully(client):
    client.post(
        "/users/register",
        json={
            "full_name": "Test Passenger",
            "email": "passenger@example.com",
            "password": "StrongPass123",
        },
    )

    login_response = client.post(
        "/users/login",
        json={
            "email": "passenger@example.com",
            "password": "StrongPass123",
        },
    )

    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    response = client.post("/users/logout", headers=headers)

    assert response.status_code == 200
    assert response.json()["message"] == "Successfully logged out"


def test_logout_revokes_access_token(client):
    client.post(
        "/users/register",
        json={
            "full_name": "Test Passenger",
            "email": "passenger@example.com",
            "password": "StrongPass123",
        },
    )

    login_response = client.post(
        "/users/login",
        json={
            "email": "passenger@example.com",
            "password": "StrongPass123",
        },
    )

    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    logout_response = client.post("/users/logout", headers=headers)
    assert logout_response.status_code == 200

    profile_response = client.get("/users/me", headers=headers)

    assert profile_response.status_code == 401
    assert profile_response.json()["detail"] == "Token has been revoked"


def test_logout_requires_authentication(client):
    response = client.post("/users/logout")

    assert response.status_code == 401
    assert response.json()["detail"] == "Authentication required"


def test_forgot_password_for_unknown_email(client, monkeypatch):
    monkeypatch.setattr(settings, "DEBUG", True)

    response = client.post(
        "/users/forgot-password",
        json={"email": "unknown@example.com"},
    )

    assert response.status_code == 200
    assert "debug_reset_token" not in response.json()


def test_forgot_password_generates_token(
    client, test_engine, monkeypatch
):
    monkeypatch.setattr(settings, "DEBUG", True)

    client.post(
        "/users/register",
        json={
            "full_name": "Test Passenger",
            "email": "passenger@example.com",
            "password": "StrongPass123",
        },
    )

    response = client.post(
        "/users/forgot-password",
        json={"email": "passenger@example.com"},
    )

    assert response.status_code == 200

    token = response.json()["debug_reset_token"]
    assert len(token) >= 20

    with Session(test_engine) as session:
        saved_token = session.exec(
            select(PasswordResetToken)
        ).first()

        assert saved_token is not None
        assert saved_token.token_hash != token
        assert len(saved_token.token_hash) == 64


def test_reset_password_successfully(client, monkeypatch):
    monkeypatch.setattr(settings, "DEBUG", True)

    client.post(
        "/users/register",
        json={
            "full_name": "Test Passenger",
            "email": "passenger@example.com",
            "password": "StrongPass123",
        },
    )
    login_before_reset = client.post(
        "/users/login",
        json={
            "email": "passenger@example.com",
            "password": "StrongPass123",
        },
    )

    old_access_token = login_before_reset.json()["access_token"]

    forgot_response = client.post(
        "/users/forgot-password",
        json={"email": "passenger@example.com"},
    )

    token = forgot_response.json()["debug_reset_token"]

    reset_response = client.post(
        "/users/reset-password",
        json={
            "token": token,
            "new_password": "NewStrongPass456",
        },
    )

    assert reset_response.status_code == 200

    old_token_response = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {old_access_token}"},
    )

    assert old_token_response.status_code == 401

    old_login = client.post(
        "/users/login",
        json={
            "email": "passenger@example.com",
            "password": "StrongPass123",
        },
    )

    new_login = client.post(
        "/users/login",
        json={
            "email": "passenger@example.com",
            "password": "NewStrongPass456",
        },
    )

    assert old_login.status_code == 401
    assert new_login.status_code == 200

    old_token_response = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {old_access_token}"},
    )

    assert old_token_response.status_code == 401


def test_reset_password_rejects_reused_token(client, monkeypatch):
    monkeypatch.setattr(settings, "DEBUG", True)

    client.post(
        "/users/register",
        json={
            "full_name": "Test Passenger",
            "email": "passenger@example.com",
            "password": "StrongPass123",
        },
    )

    forgot_response = client.post(
        "/users/forgot-password",
        json={"email": "passenger@example.com"},
    )

    token = forgot_response.json()["debug_reset_token"]

    payload = {
        "token": token,
        "new_password": "NewStrongPass456",
    }

    first_response = client.post("/users/reset-password", json=payload)
    second_response = client.post("/users/reset-password", json=payload)

    assert first_response.status_code == 200
    assert second_response.status_code == 400


def test_reset_password_rejects_expired_token(
    client, test_engine, monkeypatch
):
    monkeypatch.setattr(settings, "DEBUG", True)

    client.post(
        "/users/register",
        json={
            "full_name": "Test Passenger",
            "email": "passenger@example.com",
            "password": "StrongPass123",
        },
    )

    forgot_response = client.post(
        "/users/forgot-password",
        json={"email": "passenger@example.com"},
    )

    token = forgot_response.json()["debug_reset_token"]

    with Session(test_engine) as session:
        saved_token = session.exec(
            select(PasswordResetToken)
        ).first()

        saved_token.expires_at = (
            datetime.now(timezone.utc) - timedelta(minutes=1)
        )
        session.add(saved_token)
        session.commit()

    response = client.post(
        "/users/reset-password",
        json={
            "token": token,
            "new_password": "NewStrongPass456",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid or expired reset token"
