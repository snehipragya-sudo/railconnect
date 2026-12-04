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
        return create_access_token(user.id)


def create_train(client, headers):
    response = client.post(
        "/trains/",
        json={
            "train_number": "12951",
            "name": "Mumbai Rajdhani",
            "train_type": "SUPERFAST",
        },
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()["id"]


def create_coach(client, headers, train_id, capacity=3):
    response = client.post(
        f"/trains/{train_id}/coaches",
        json={
            "coach_number": "B1",
            "coach_type": "THIRD_AC",
            "capacity": capacity,
        },
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_passenger_cannot_create_coach(client, test_engine):
    admin_token = create_test_user(test_engine, UserRole.ADMIN)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    train_id = create_train(client, admin_headers)

    passenger_token = create_test_user(test_engine, UserRole.PASSENGER)

    response = client.post(
        f"/trains/{train_id}/coaches",
        json={
            "coach_number": "B1",
            "coach_type": "THIRD_AC",
            "capacity": 3,
        },
        headers={"Authorization": f"Bearer {passenger_token}"},
    )

    assert response.status_code == 403


def test_admin_can_create_coach(client, test_engine):
    token = create_test_user(test_engine, UserRole.ADMIN)
    headers = {"Authorization": f"Bearer {token}"}
    train_id = create_train(client, headers)

    response = client.post(
        f"/trains/{train_id}/coaches",
        json={
            "coach_number": "B1",
            "coach_type": "THIRD_AC",
            "capacity": 3,
        },
        headers=headers,
    )

    assert response.status_code == 201
    assert response.json()["coach_number"] == "B1"
    assert response.json()["capacity"] == 3


def test_duplicate_coach_number_is_rejected(client, test_engine):
    token = create_test_user(test_engine, UserRole.ADMIN)
    headers = {"Authorization": f"Bearer {token}"}
    train_id = create_train(client, headers)

    payload = {
        "coach_number": "B1",
        "coach_type": "THIRD_AC",
        "capacity": 3,
    }

    first = client.post(
        f"/trains/{train_id}/coaches", json=payload, headers=headers
    )
    second = client.post(
        f"/trains/{train_id}/coaches", json=payload, headers=headers
    )

    assert first.status_code == 201
    assert second.status_code == 409


def test_public_can_list_active_coaches(client, test_engine):
    token = create_test_user(test_engine, UserRole.ADMIN)
    headers = {"Authorization": f"Bearer {token}"}
    train_id = create_train(client, headers)

    create_coach(client, headers, train_id)

    response = client.get(f"/trains/{train_id}/coaches")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["coach_number"] == "B1"


def test_passenger_cannot_create_seat(client, test_engine):
    admin_token = create_test_user(test_engine, UserRole.ADMIN)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    train_id = create_train(client, admin_headers)
    coach_id = create_coach(client, admin_headers, train_id)

    passenger_token = create_test_user(test_engine, UserRole.PASSENGER)

    response = client.post(
        f"/coaches/{coach_id}/seats",
        json={"seat_number": 1, "berth_type": "LOWER"},
        headers={"Authorization": f"Bearer {passenger_token}"},
    )

    assert response.status_code == 403


def test_admin_can_create_seat(client, test_engine):
    token = create_test_user(test_engine, UserRole.ADMIN)
    headers = {"Authorization": f"Bearer {token}"}
    train_id = create_train(client, headers)
    coach_id = create_coach(client, headers, train_id)

    response = client.post(
        f"/coaches/{coach_id}/seats",
        json={"seat_number": 1, "berth_type": "LOWER"},
        headers=headers,
    )

    assert response.status_code == 201
    assert response.json()["seat_number"] == 1
    assert response.json()["berth_type"] == "LOWER"


def test_duplicate_seat_number_is_rejected(client, test_engine):
    token = create_test_user(test_engine, UserRole.ADMIN)
    headers = {"Authorization": f"Bearer {token}"}
    train_id = create_train(client, headers)
    coach_id = create_coach(client, headers, train_id)

    payload = {"seat_number": 1, "berth_type": "LOWER"}

    first = client.post(
        f"/coaches/{coach_id}/seats", json=payload, headers=headers
    )
    second = client.post(
        f"/coaches/{coach_id}/seats", json=payload, headers=headers
    )

    assert first.status_code == 201
    assert second.status_code == 409


def test_seat_number_cannot_exceed_capacity(client, test_engine):
    token = create_test_user(test_engine, UserRole.ADMIN)
    headers = {"Authorization": f"Bearer {token}"}
    train_id = create_train(client, headers)
    coach_id = create_coach(client, headers, train_id, capacity=2)

    response = client.post(
        f"/coaches/{coach_id}/seats",
        json={"seat_number": 3, "berth_type": "UPPER"},
        headers=headers,
    )

    assert response.status_code == 422


def test_coach_cannot_have_more_seats_than_capacity(client, test_engine):
    token = create_test_user(test_engine, UserRole.ADMIN)
    headers = {"Authorization": f"Bearer {token}"}
    train_id = create_train(client, headers)
    coach_id = create_coach(client, headers, train_id, capacity=2)

    first = client.post(
        f"/coaches/{coach_id}/seats",
        json={"seat_number": 1, "berth_type": "LOWER"},
        headers=headers,
    )
    second = client.post(
        f"/coaches/{coach_id}/seats",
        json={"seat_number": 2, "berth_type": "UPPER"},
        headers=headers,
    )
    third = client.post(
        f"/coaches/{coach_id}/seats",
        json={"seat_number": 1, "berth_type": "MIDDLE"},
        headers=headers,
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert third.status_code == 409
    assert third.json()["detail"] == "Coach has reached its seat capacity"


def test_public_can_list_seats(client, test_engine):
    token = create_test_user(test_engine, UserRole.ADMIN)
    headers = {"Authorization": f"Bearer {token}"}
    train_id = create_train(client, headers)
    coach_id = create_coach(client, headers, train_id)

    client.post(
        f"/coaches/{coach_id}/seats",
        json={"seat_number": 2, "berth_type": "UPPER"},
        headers=headers,
    )
    client.post(
        f"/coaches/{coach_id}/seats",
        json={"seat_number": 1, "berth_type": "LOWER"},
        headers=headers,
    )

    response = client.get(f"/coaches/{coach_id}/seats")

    assert response.status_code == 200
    assert [seat["seat_number"] for seat in response.json()] == [1, 2]
