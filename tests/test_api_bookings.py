
from decimal import Decimal

from sqlmodel import Session, select

from app.models.booking import Booking, BookingStatus
from app.models.fare_rule import FareRule
from app.models.journey_seat import JourneySeat, JourneySeatStatus


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def booking_payload(setup, source=None, destination=None):
    return {
        "journey_id": setup["journey_id"],
        "source_station_id": source or setup["source_station_id"],
        "destination_station_id": destination or setup["destination_station_id"],
        "seat_id": setup["seat_id"],
    }


def test_booking_requires_authentication(client, booking_setup):
    response = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
    )
    assert response.status_code == 401


def test_passenger_can_book_available_seat(client, booking_setup):
    response = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
        headers=auth(booking_setup["passenger1_token"]),
    )

    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "CONFIRMED"
    assert data["seat_id"] == booking_setup["seat_id"]
    assert len(data["pnr"]) == 10
    assert Decimal(str(data["total_fare"])) == Decimal("450.00")


def test_overlapping_booking_is_rejected(client, booking_setup):
    first = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
        headers=auth(booking_setup["passenger1_token"]),
    )
    second = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
        headers=auth(booking_setup["passenger2_token"]),
    )

    assert first.status_code == 201
    assert second.status_code == 409


def test_adjacent_segments_can_use_same_seat(client, booking_setup):
    first = client.post(
        "/bookings/",
        json=booking_payload(
            booking_setup,
            destination=booking_setup["middle_station_id"],
        ),
        headers=auth(booking_setup["passenger1_token"]),
    )
    second = client.post(
        "/bookings/",
        json=booking_payload(
            booking_setup,
            source=booking_setup["middle_station_id"],
        ),
        headers=auth(booking_setup["passenger2_token"]),
    )

    assert first.status_code == 201
    assert second.status_code == 201


def test_cancelling_booking_releases_seat(
    client, booking_setup
):
    first = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
        headers=auth(booking_setup["passenger1_token"]),
    )
    assert first.status_code == 201

    booking_id = first.json()["id"]

    cancellation = client.patch(
        f"/bookings/{booking_id}/cancel",
        headers=auth(booking_setup["passenger1_token"]),
    )
    assert cancellation.status_code == 200
    assert cancellation.json()["status"] == "CANCELLED"

    second = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
        headers=auth(booking_setup["passenger2_token"]),
    )
    assert second.status_code == 201


def test_passenger_cannot_access_another_users_booking(
    client, booking_setup
):
    response = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
        headers=auth(booking_setup["passenger1_token"]),
    )
    assert response.status_code == 201

    booking_id = response.json()["id"]

    other_user_response = client.get(
        f"/bookings/{booking_id}",
        headers=auth(booking_setup["passenger2_token"]),
    )
    assert other_user_response.status_code == 404


def test_passenger_can_view_own_bookings(client, booking_setup):
    created = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
        headers=auth(booking_setup["passenger1_token"]),
    )
    assert created.status_code == 201

    response = client.get(
        "/bookings/my",
        headers=auth(booking_setup["passenger1_token"]),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == created.json()["id"]


def test_public_pnr_lookup(client, booking_setup):
    created = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
        headers=auth(booking_setup["passenger1_token"]),
    )
    assert created.status_code == 201

    pnr = created.json()["pnr"]
    response = client.get(f"/bookings/pnr/{pnr.lower()}")

    assert response.status_code == 200
    assert response.json()["pnr"] == pnr
    assert response.json()["status"] == "CONFIRMED"
    assert "passenger_id" not in response.json()


def test_booking_cannot_be_cancelled_twice(client, booking_setup):
    created = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
        headers=auth(booking_setup["passenger1_token"]),
    )
    assert created.status_code == 201

    booking_id = created.json()["id"]
    headers = auth(booking_setup["passenger1_token"])

    first = client.patch(
        f"/bookings/{booking_id}/cancel",
        headers=headers,
    )
    second = client.patch(
        f"/bookings/{booking_id}/cancel",
        headers=headers,
    )

    assert first.status_code == 200
    assert second.status_code == 409


def test_booking_rejected_for_deactivated_train(
    client, booking_setup, test_engine
):
    with Session(test_engine) as session:
        from app.models.train import Train

        train = session.get(Train, booking_setup["train_id"])
        train.is_active = False
        session.add(train)
        session.commit()

    response = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
        headers=auth(booking_setup["passenger1_token"]),
    )

    assert response.status_code == 404


def test_booking_fare_snapshot_survives_fare_rule_update(
    client, booking_setup, test_engine
):
    created = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
        headers=auth(booking_setup["passenger1_token"]),
    )
    assert created.status_code == 201

    booking_id = created.json()["id"]

    with Session(test_engine) as session:
        fare_rule = session.exec(select(FareRule)).first()
        fare_rule.base_fare = Decimal("500.00")
        session.add(fare_rule)
        session.commit()

    response = client.get(
        f"/bookings/{booking_id}",
        headers=auth(booking_setup["passenger1_token"]),
    )

    assert response.status_code == 200
    assert Decimal(str(response.json()["total_fare"])) == Decimal("450.00")
    assert Decimal(str(response.json()["base_fare"])) == Decimal("50.00")
