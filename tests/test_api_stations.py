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


def station_payload(code="NDLS", name="New Delhi"):
    return {
        "station_code": code,
        "name": name,
        "city": "New Delhi",
        "state": "Delhi",
    }


def test_unauthenticated_user_cannot_create_station(client):
    response = client.post("/stations/", json=station_payload())

    assert response.status_code == 401


def test_passenger_cannot_create_station(client, test_engine):
    token = create_test_user(test_engine, UserRole.PASSENGER)

    response = client.post(
        "/stations/",
        json=station_payload(),
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_admin_can_create_station_and_code_is_normalized(client, test_engine):
    token = create_test_user(test_engine, UserRole.ADMIN)

    response = client.post(
        "/stations/",
        json=station_payload(code=" ndls "),
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    assert response.json()["station_code"] == "NDLS"
    assert response.json()["is_active"] is True


def test_admin_cannot_create_duplicate_station_code(client, test_engine):
    token = create_test_user(test_engine, UserRole.ADMIN)
    headers = {"Authorization": f"Bearer {token}"}

    first = client.post(
        "/stations/",
        json=station_payload("NDLS"),
        headers=headers,
    )
    second = client.post(
        "/stations/",
        json=station_payload(" ndls "),
        headers=headers,
    )

    assert first.status_code == 201
    assert second.status_code == 409


def test_public_can_list_active_stations(client, test_engine):
    token = create_test_user(test_engine, UserRole.ADMIN)
    headers = {"Authorization": f"Bearer {token}"}

    client.post("/stations/", json=station_payload("NDLS"), headers=headers)
    client.post(
        "/stations/",
        json=station_payload("BCT", "Mumbai Central"),
        headers=headers,
    )

    response = client.get("/stations/")

    assert response.status_code == 200
    codes = [station["station_code"] for station in response.json()]
    assert codes == ["BCT", "NDLS"]


def test_admin_can_deactivate_station_and_public_lookup_hides_it(
    client, test_engine
):
    token = create_test_user(test_engine, UserRole.ADMIN)
    headers = {"Authorization": f"Bearer {token}"}

    create_response = client.post(
        "/stations/",
        json=station_payload(),
        headers=headers,
    )
    station_id = create_response.json()["id"]

    deactivate_response = client.patch(
        f"/stations/{station_id}/deactivate",
        headers=headers,
    )

    assert deactivate_response.status_code == 200
    assert deactivate_response.json()["is_active"] is False

    public_response = client.get(f"/stations/{station_id}")
    assert public_response.status_code == 404
