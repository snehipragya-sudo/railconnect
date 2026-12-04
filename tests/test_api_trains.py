from sqlmodel import Session

from app.core.security import hash_password
from app.core.tokens import create_access_token
from app.models.user import User, UserRole


def create_test_user(test_engine, role):
    with Session(test_engine) as session:
        user = User(
            full_name=f"Test {role.value}",
            email=f"{role.value.lower()}@example.com",
            hashed_password=hash_password("StrongPass123"),
            role=role,
            is_active=True,
        )

        session.add(user)
        session.commit()
        session.refresh(user)

        token = create_access_token(user.id)

        return token


def test_unauthenticated_user_cannot_create_train(client):
    response = client.post(
        "/trains/",
        json={
            "train_number": "12951",
            "name": "Mumbai Rajdhani",
            "train_type": "SUPERFAST",
        },
    )

    assert response.status_code == 401


def test_passenger_cannot_create_train(client, test_engine):
    token = create_test_user(test_engine, UserRole.PASSENGER)

    response = client.post(
        "/trains/",
        json={
            "train_number": "12951",
            "name": "Mumbai Rajdhani",
            "train_type": "SUPERFAST",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin access required"


def test_admin_can_create_train(client, test_engine):
    token = create_test_user(test_engine, UserRole.ADMIN)

    response = client.post(
        "/trains/",
        json={
            "train_number": "12951",
            "name": "Mumbai Rajdhani",
            "train_type": "SUPERFAST",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201

    data = response.json()
    assert data["train_number"] == "12951"
    assert data["name"] == "Mumbai Rajdhani"
    assert data["train_type"] == "SUPERFAST"
    assert data["is_active"] is True


def test_admin_cannot_create_duplicate_train(client, test_engine):
    token = create_test_user(test_engine, UserRole.ADMIN)
    headers = {"Authorization": f"Bearer {token}"}

    payload = {
        "train_number": "12951",
        "name": "Mumbai Rajdhani",
        "train_type": "SUPERFAST",
    }

    first = client.post("/trains/", json=payload, headers=headers)
    second = client.post("/trains/", json=payload, headers=headers)

    assert first.status_code == 201
    assert second.status_code == 409
    assert second.json()["detail"] == "Train number already exists"


def test_admin_can_update_train(client, test_engine):
    token = create_test_user(test_engine, UserRole.ADMIN)
    headers = {"Authorization": f"Bearer {token}"}

    create_response = client.post(
        "/trains/",
        json={
            "train_number": "12951",
            "name": "Mumbai Rajdhani",
            "train_type": "SUPERFAST",
        },
        headers=headers,
    )

    train_id = create_response.json()["id"]

    response = client.patch(
        f"/trains/{train_id}",
        json={"name": "Updated Mumbai Rajdhani"},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Mumbai Rajdhani"
    assert response.json()["train_number"] == "12951"


def test_passenger_cannot_update_train(client, test_engine):
    admin_token = create_test_user(test_engine, UserRole.ADMIN)

    create_response = client.post(
        "/trains/",
        json={
            "train_number": "12951",
            "name": "Mumbai Rajdhani",
            "train_type": "SUPERFAST",
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    train_id = create_response.json()["id"]
    passenger_token = create_test_user(test_engine, UserRole.PASSENGER)

    response = client.patch(
        f"/trains/{train_id}",
        json={"name": "Unauthorized Update"},
        headers={"Authorization": f"Bearer {passenger_token}"},
    )

    assert response.status_code == 403


def test_admin_can_deactivate_train(client, test_engine):
    token = create_test_user(test_engine, UserRole.ADMIN)
    headers = {"Authorization": f"Bearer {token}"}

    create_response = client.post(
        "/trains/",
        json={
            "train_number": "12951",
            "name": "Mumbai Rajdhani",
            "train_type": "SUPERFAST",
        },
        headers=headers,
    )

    train_id = create_response.json()["id"]

    deactivate_response = client.patch(
        f"/trains/{train_id}/deactivate",
        headers=headers,
    )

    assert deactivate_response.status_code == 200
    assert deactivate_response.json()["is_active"] is False

    public_response = client.get(f"/trains/{train_id}")

    assert public_response.status_code == 404
    assert public_response.json()["detail"] == "Train not found"
