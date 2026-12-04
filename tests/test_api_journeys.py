
from decimal import Decimal

import pytest
from sqlmodel import Session, select

from app.core.security import hash_password
from app.core.tokens import create_access_token
from app.models.booking import Booking, BookingStatus
from app.models.journey import Journey, JourneyStatus
from app.models.journey_seat import JourneySeat, JourneySeatStatus
from app.models.user import User, UserRole


@pytest.fixture
def admin_token(test_engine):
    with Session(test_engine) as session:
        admin = User(
            full_name="Test Admin",
            email="admin@example.com",
            hashed_password=hash_password("StrongPass123"),
            role=UserRole.ADMIN,
            is_active=True,
        )

        session.add(admin)
        session.commit()
        session.refresh(admin)

        return create_access_token(admin.id)


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_cancel_journey_requires_authentication(client, booking_setup):
    response = client.patch(
        f"/journeys/{booking_setup['journey_id']}/cancel"
    )

    assert response.status_code == 401


def test_passenger_cannot_cancel_journey(client, booking_setup):
    response = client.patch(
        f"/journeys/{booking_setup['journey_id']}/cancel",
        headers=auth(booking_setup["passenger1_token"]),
    )

    assert response.status_code == 403


def test_admin_can_cancel_journey_and_refund_all_bookings(
    client,
    test_engine,
    booking_setup,
    admin_token,
):
    # Book the first half of the route.
    first_booking = client.post(
        "/bookings/",
        json={
            "journey_id": booking_setup["journey_id"],
            "source_station_id": booking_setup["source_station_id"],
            "destination_station_id": booking_setup["middle_station_id"],
            "seat_id": booking_setup["seat_id"],
        },
        headers=auth(booking_setup["passenger1_token"]),
    )

    # Book the adjacent half using the same seat.
    second_booking = client.post(
        "/bookings/",
        json={
            "journey_id": booking_setup["journey_id"],
            "source_station_id": booking_setup["middle_station_id"],
            "destination_station_id": booking_setup["destination_station_id"],
            "seat_id": booking_setup["seat_id"],
        },
        headers=auth(booking_setup["passenger2_token"]),
    )

    assert first_booking.status_code == 201
    assert second_booking.status_code == 201

    # Verify that the seat is unavailable for the complete route.
    availability_before = client.get(
        f"/journeys/{booking_setup['journey_id']}/availability",
        params={
            "source_station_id": booking_setup["source_station_id"],
            "destination_station_id": booking_setup["destination_station_id"],
        },
    )

    assert availability_before.status_code == 200
    assert availability_before.json()["total_available_seats"] == 0

    # Admin cancels the journey.
    response = client.patch(
        f"/journeys/{booking_setup['journey_id']}/cancel",
        headers=auth(admin_token),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"

    # Verify every booking and seat record in the database.
    with Session(test_engine) as session:
        bookings = session.exec(
            select(Booking).where(
                Booking.journey_id == booking_setup["journey_id"]
            )
        ).all()

        assert len(bookings) == 2

        for booking in bookings:
            assert booking.status == BookingStatus.CANCELLED
            assert booking.refund_amount == booking.total_fare
            assert booking.cancellation_charge == Decimal("0.00")
            assert booking.cancelled_at is not None

        journey_seats = session.exec(
            select(JourneySeat).where(
                JourneySeat.journey_id == booking_setup["journey_id"]
            )
        ).all()

        assert len(journey_seats) == 2

        for journey_seat in journey_seats:
            assert journey_seat.status == JourneySeatStatus.CANCELLED

        journey = session.get(Journey, booking_setup["journey_id"])
        assert journey.status == JourneyStatus.CANCELLED

    # The journey is cancelled, so availability must no longer be accessible.
    availability_after = client.get(
        f"/journeys/{booking_setup['journey_id']}/availability",
        params={
            "source_station_id": booking_setup["source_station_id"],
            "destination_station_id": booking_setup["destination_station_id"],
        },
    )

    assert availability_after.status_code == 404

    # A second cancellation must not issue another refund.
    repeated_response = client.patch(
        f"/journeys/{booking_setup['journey_id']}/cancel",
        headers=auth(admin_token),
    )

    assert repeated_response.status_code == 409


def test_admin_can_cancel_journey_without_bookings(
    client,
    booking_setup,
    admin_token,
):
    response = client.patch(
        f"/journeys/{booking_setup['journey_id']}/cancel",
        headers=auth(admin_token),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"
