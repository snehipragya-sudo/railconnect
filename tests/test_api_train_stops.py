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


def create_route_setup(client, test_engine):
    token = create_test_user(test_engine, UserRole.ADMIN)
    headers = {"Authorization": f"Bearer {token}"}

    train = client.post(
        "/trains/",
        json={
            "train_number": "12951",
            "name": "Mumbai Rajdhani",
            "train_type": "SUPERFAST",
        },
        headers=headers,
    )
    assert train.status_code == 201

    station_ids = []
    for code, name, city in [
        ("NDLS", "New Delhi", "New Delhi"),
        ("KOTA", "Kota Junction", "Kota"),
        ("BCT", "Mumbai Central", "Mumbai"),
    ]:
        response = client.post(
            "/stations/",
            json={
                "station_code": code,
                "name": name,
                "city": city,
                "state": "Test State",
            },
            headers=headers,
        )
        assert response.status_code == 201
        station_ids.append(response.json()["id"])

    return headers, train.json()["id"], station_ids


def stop_payload(station_id, sequence, distance, arrival, departure):
    return {
        "station_id": station_id,
        "stop_sequence": sequence,
        "distance_from_origin_km": distance,
        "arrival_time": arrival,
        "departure_time": departure,
    }


def test_passenger_cannot_add_train_stop(client, test_engine):
    _, train_id, station_ids = create_route_setup(client, test_engine)
    token = create_test_user(test_engine, UserRole.PASSENGER)

    response = client.post(
        f"/trains/{train_id}/stops",
        json=stop_payload(station_ids[0], 1, 0, None, "16:00:00"),
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_admin_can_add_train_stop(client, test_engine):
    headers, train_id, station_ids = create_route_setup(client, test_engine)

    response = client.post(
        f"/trains/{train_id}/stops",
        json=stop_payload(station_ids[0], 1, 0, None, "16:00:00"),
        headers=headers,
    )

    assert response.status_code == 201
    assert response.json()["stop_sequence"] == 1
    assert response.json()["station_code"] == "NDLS"


def test_admin_cannot_add_duplicate_stop_sequence(client, test_engine):
    headers, train_id, station_ids = create_route_setup(client, test_engine)

    first = client.post(
        f"/trains/{train_id}/stops",
        json=stop_payload(station_ids[0], 1, 0, None, "16:00:00"),
        headers=headers,
    )
    second = client.post(
        f"/trains/{train_id}/stops",
        json=stop_payload(station_ids[1], 1, 100, "17:00:00", None),
        headers=headers,
    )

    assert first.status_code == 201
    assert second.status_code == 409


def test_train_stop_distance_cannot_decrease_along_route(client, test_engine):
    headers, train_id, station_ids = create_route_setup(client, test_engine)

    second = client.post(
        f"/trains/{train_id}/stops",
        json=stop_payload(station_ids[1], 2, 100, "17:00:00", "17:05:00"),
        headers=headers,
    )
    assert second.status_code == 201

    first = client.post(
        f"/trains/{train_id}/stops",
        json=stop_payload(station_ids[0], 1, 150, None, "16:00:00"),
        headers=headers,
    )

    assert first.status_code == 422


def test_departure_cannot_be_before_arrival_on_same_day(client, test_engine):
    headers, train_id, station_ids = create_route_setup(client, test_engine)

    response = client.post(
        f"/trains/{train_id}/stops",
        json={
            "station_id": station_ids[0],
            "stop_sequence": 1,
            "distance_from_origin_km": 0,
            "arrival_time": "23:00:00",
            "arrival_day_offset": 0,
            "departure_time": "01:00:00",
            "departure_day_offset": 0,
        },
        headers=headers,
    )

    assert response.status_code == 422


def test_overnight_stop_with_next_day_departure_is_valid(client, test_engine):
    headers, train_id, station_ids = create_route_setup(client, test_engine)

    response = client.post(
        f"/trains/{train_id}/stops",
        json={
            "station_id": station_ids[1],
            "stop_sequence": 1,
            "distance_from_origin_km": 100,
            "arrival_time": "23:00:00",
            "arrival_day_offset": 0,
            "departure_time": "01:00:00",
            "departure_day_offset": 1,
        },
        headers=headers,
    )

    assert response.status_code == 201
    assert response.json()["departure_day_offset"] == 1


def test_public_route_is_returned_in_stop_sequence_order(client, test_engine):
    headers, train_id, station_ids = create_route_setup(client, test_engine)

    second = client.post(
        f"/trains/{train_id}/stops",
        json=stop_payload(station_ids[1], 2, 100, "17:00:00", "17:05:00"),
        headers=headers,
    )
    first = client.post(
        f"/trains/{train_id}/stops",
        json=stop_payload(station_ids[0], 1, 0, None, "16:00:00"),
        headers=headers,
    )

    assert second.status_code == 201
    assert first.status_code == 201

    response = client.get(f"/trains/{train_id}/stops")

    assert response.status_code == 200
    assert [s["stop_sequence"] for s in response.json()] == [1, 2]
    assert [s["station_code"] for s in response.json()] == ["NDLS", "KOTA"]
