import pytest

from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

import app.models
from app.main import app
from app.db.session import get_session
from datetime import date, time, timedelta
from decimal import Decimal

from app.core.security import hash_password
from app.core.tokens import create_access_token
from app.models.booking import Booking
from app.models.coach import Coach, CoachType
from app.models.fare_rule import FareRule
from app.models.journey import Journey
from app.models.seat import Seat, BerthType
from app.models.station import Station
from app.models.train import Train, TrainType
from app.models.train_stop import TrainStop
from app.models.user import User, UserRole


@pytest.fixture(name="test_engine")
def test_engine_fixture():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    SQLModel.metadata.create_all(engine)

    # Reproduce the custom SQLite triggers from the Alembic migration.
    with engine.begin() as connection:
        connection.exec_driver_sql("""
            CREATE TRIGGER prevent_overlapping_journey_seats_insert
            BEFORE INSERT ON journey_seats
            WHEN NEW.status = 'BOOKED'
            AND EXISTS (
                SELECT 1
                FROM journey_seats existing
                WHERE existing.journey_id = NEW.journey_id
                  AND existing.seat_id = NEW.seat_id
                  AND existing.status = 'BOOKED'
                  AND NEW.start_sequence < existing.end_sequence
                  AND existing.start_sequence < NEW.end_sequence
            )
            BEGIN
                SELECT RAISE(
                    ABORT,
                    'Seat already booked for overlapping journey segment'
                );
            END;
        """)

        connection.exec_driver_sql("""
            CREATE TRIGGER prevent_overlapping_journey_seats_update
            BEFORE UPDATE ON journey_seats
            WHEN NEW.status = 'BOOKED'
            AND EXISTS (
                SELECT 1
                FROM journey_seats existing
                WHERE existing.journey_id = NEW.journey_id
                  AND existing.seat_id = NEW.seat_id
                  AND existing.status = 'BOOKED'
                  AND existing.id != NEW.id
                  AND NEW.start_sequence < existing.end_sequence
                  AND existing.start_sequence < NEW.end_sequence
            )
            BEGIN
                SELECT RAISE(
                    ABORT,
                    'Seat already booked for overlapping journey segment'
                );
            END;
        """)

    yield engine

    SQLModel.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture(name="client")
def client_fixture(test_engine):
    def override_get_session():
        with Session(test_engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()

@pytest.fixture
def booking_setup(test_engine):
    with Session(test_engine) as session:
        # Create two passengers.
        passenger1 = User(
            full_name="Passenger One",
            email="passenger1@example.com",
            hashed_password=hash_password("StrongPass123"),
            role=UserRole.PASSENGER,
            is_active=True,
        )

        passenger2 = User(
            full_name="Passenger Two",
            email="passenger2@example.com",
            hashed_password=hash_password("StrongPass123"),
            role=UserRole.PASSENGER,
            is_active=True,
        )

        session.add_all([passenger1, passenger2])
        session.commit()
        session.refresh(passenger1)
        session.refresh(passenger2)

        passenger1_token = create_access_token(passenger1.id)
        passenger2_token = create_access_token(passenger2.id)

        # Create train.
        train = Train(
            train_number="22999",
            name="Test Express",
            train_type=TrainType.SUPERFAST,
            is_active=True,
        )
        session.add(train)
        session.commit()
        session.refresh(train)

        # Create three stations.
        stations = [
            Station(
                station_code="TST1",
                name="Test Station One",
                city="Delhi",
                state="Delhi",
                is_active=True,
            ),
            Station(
                station_code="TST2",
                name="Test Station Two",
                city="Kanpur",
                state="Uttar Pradesh",
                is_active=True,
            ),
            Station(
                station_code="TST3",
                name="Test Station Three",
                city="Lucknow",
                state="Uttar Pradesh",
                is_active=True,
            ),
        ]

        session.add_all(stations)
        session.commit()

        for station in stations:
            session.refresh(station)

        # Configure a three-stop route.
        stops = [
            TrainStop(
                train_id=train.id,
                station_id=stations[0].id,
                stop_sequence=1,
                distance_from_origin_km=0,
                departure_time=time(10, 0),
            ),
            TrainStop(
                train_id=train.id,
                station_id=stations[1].id,
                stop_sequence=2,
                distance_from_origin_km=100,
                arrival_time=time(12, 0),
                departure_time=time(12, 10),
            ),
            TrainStop(
                train_id=train.id,
                station_id=stations[2].id,
                stop_sequence=3,
                distance_from_origin_km=200,
                arrival_time=time(14, 0),
            ),
        ]

        session.add_all(stops)

        # Create one sleeper coach and one seat.
        coach = Coach(
            train_id=train.id,
            coach_number="S1",
            coach_type=CoachType.SLEEPER,
            capacity=1,
            is_active=True,
        )
        session.add(coach)
        session.commit()
        session.refresh(coach)

        seat = Seat(
            coach_id=coach.id,
            seat_number=1,
            berth_type=BerthType.LOWER,
            is_active=True,
        )
        session.add(seat)

        # Configure fare rule.
        fare_rule = FareRule(
            coach_type=CoachType.SLEEPER,
            base_fare=Decimal("50.00"),
            per_km_rate=Decimal("2.00"),
            minimum_fare=Decimal("100.00"),
            is_active=True,
        )
        session.add(fare_rule)

        # Create a future journey.
        journey = Journey(
            train_id=train.id,
            journey_date=date.today() + timedelta(days=5),
        )
        session.add(journey)

        session.commit()
        session.refresh(seat)
        session.refresh(journey)

        return {
            "passenger1_token": passenger1_token,
            "passenger2_token": passenger2_token,
            "journey_id": journey.id,
            "train_id": train.id,
            "source_station_id": stations[0].id,
            "middle_station_id": stations[1].id,
            "destination_station_id": stations[2].id,
            "seat_id": seat.id,
        }


def booking_payload(setup, source=None, destination=None):
    return {
        "journey_id": setup["journey_id"],
        "source_station_id": source or setup["source_station_id"],
        "destination_station_id": destination or setup["destination_station_id"],
        "seat_id": setup["seat_id"],
    }


def auth(token):
    return {"Authorization": f"Bearer {token}"}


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
    first_response = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
        headers=auth(booking_setup["passenger1_token"]),
    )

    second_response = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
        headers=auth(booking_setup["passenger2_token"]),
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert "overlapping journey segment" in second_response.json()["detail"]


def test_adjacent_segments_can_use_same_seat(client, booking_setup):
    first_response = client.post(
        "/bookings/",
        json=booking_payload(
            booking_setup,
            source=booking_setup["source_station_id"],
            destination=booking_setup["middle_station_id"],
        ),
        headers=auth(booking_setup["passenger1_token"]),
    )

    second_response = client.post(
        "/bookings/",
        json=booking_payload(
            booking_setup,
            source=booking_setup["middle_station_id"],
            destination=booking_setup["destination_station_id"],
        ),
        headers=auth(booking_setup["passenger2_token"]),
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 201
    assert first_response.json()["seat_id"] == second_response.json()["seat_id"]


def test_cancelling_booking_releases_seat(client, booking_setup):
    headers1 = auth(booking_setup["passenger1_token"])
    headers2 = auth(booking_setup["passenger2_token"])

    first_response = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
        headers=headers1,
    )
    assert first_response.status_code == 201

    booking_id = first_response.json()["id"]

    cancel_response = client.patch(
        f"/bookings/{booking_id}/cancel",
        headers=headers1,
    )

    assert cancel_response.status_code == 200
    assert cancel_response.json()["status"] == "CANCELLED"
    assert cancel_response.json()["refund_amount"] is not None

    second_response = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
        headers=headers2,
    )

    assert second_response.status_code == 201


def test_passenger_cannot_access_another_users_booking(client, booking_setup):
    first_response = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
        headers=auth(booking_setup["passenger1_token"]),
    )
    assert first_response.status_code == 201

    booking_id = first_response.json()["id"]

    response = client.get(
        f"/bookings/{booking_id}",
        headers=auth(booking_setup["passenger2_token"]),
    )

    assert response.status_code == 404


def test_passenger_can_view_own_bookings(client, booking_setup):
    create_response = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
        headers=auth(booking_setup["passenger1_token"]),
    )
    assert create_response.status_code == 201

    response = client.get(
        "/bookings/my",
        headers=auth(booking_setup["passenger1_token"]),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["pnr"] == create_response.json()["pnr"]


def test_pnr_lookup_returns_booking_status(client, booking_setup):
    create_response = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
        headers=auth(booking_setup["passenger1_token"]),
    )
    assert create_response.status_code == 201

    pnr = create_response.json()["pnr"]

    response = client.get(f"/bookings/pnr/{pnr}")

    assert response.status_code == 200
    assert response.json()["pnr"] == pnr
    assert response.json()["status"] == "CONFIRMED"


def test_cancelled_booking_cannot_be_cancelled_again(client, booking_setup):
    headers = auth(booking_setup["passenger1_token"])

    create_response = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
        headers=headers,
    )
    assert create_response.status_code == 201

    booking_id = create_response.json()["id"]

    first_cancel = client.patch(
        f"/bookings/{booking_id}/cancel",
        headers=headers,
    )
    second_cancel = client.patch(
        f"/bookings/{booking_id}/cancel",
        headers=headers,
    )

    assert first_cancel.status_code == 200
    assert second_cancel.status_code == 409

def test_booking_rejected_for_deactivated_train(
    client,
    booking_setup,
    test_engine,
):
    # Deactivate the train directly in the test database.
    with Session(test_engine) as session:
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
    assert response.json()["detail"] == "Active train not found"


def test_booking_fare_remains_unchanged_after_fare_rule_update(
    client,
    booking_setup,
    test_engine,
):
    # Create booking using the original fare rule.
    create_response = client.post(
        "/bookings/",
        json=booking_payload(booking_setup),
        headers=auth(booking_setup["passenger1_token"]),
    )

    assert create_response.status_code == 201

    booking_id = create_response.json()["id"]
    original_fare = Decimal(str(create_response.json()["total_fare"]))

    # Change the fare rule after booking confirmation.
    with Session(test_engine) as session:
        fare_rule = session.exec(
            select(FareRule).where(
                FareRule.coach_type == CoachType.SLEEPER
            )
        ).first()

        fare_rule.base_fare = Decimal("100.00")
        fare_rule.per_km_rate = Decimal("5.00")
        session.add(fare_rule)
        session.commit()

    # Retrieve the original booking.
    response = client.get(
        f"/bookings/{booking_id}",
        headers=auth(booking_setup["passenger1_token"]),
    )

    assert response.status_code == 200
    assert Decimal(str(response.json()["total_fare"])) == original_fare
    assert original_fare == Decimal("450.00")
