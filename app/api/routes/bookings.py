import secrets
from datetime import date, datetime, timezone, timedelta
from decimal import Decimal, ROUND_HALF_UP
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.api.dependencies import get_current_user
from app.db.session import get_session
from app.models.booking import Booking, BookingStatus
from app.models.coach import Coach
from app.models.fare_rule import FareRule
from app.models.journey import Journey, JourneyStatus
from app.models.journey_seat import JourneySeat, JourneySeatStatus
from app.models.seat import Seat
from app.models.train_stop import TrainStop
from app.models.user import User
from app.schemas.booking import (
    BookingCreate,
    BookingRead,
    BookingConfirmation,
)
from app.schemas.pnr import PNRStatusRead
from app.core.cancellation import calculate_refund
from app.models.train import Train


router = APIRouter(prefix="/bookings", tags=["Bookings"])

CENT = Decimal("0.01")
INDIA_TIMEZONE = ZoneInfo("Asia/Kolkata")


@router.post(
    "/",
    response_model=BookingConfirmation,
    status_code=status.HTTP_201_CREATED,
)
def create_booking(
    booking_data: BookingCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    journey = session.get(Journey, booking_data.journey_id)

    if journey is None or journey.status != JourneyStatus.SCHEDULED:
        raise HTTPException(404, "Scheduled journey not found")
    train = session.get(Train, journey.train_id)

    if train is None or not train.is_active:
        raise HTTPException(404, "Active train not found")

    if journey.journey_date < date.today():
        raise HTTPException(422, "Cannot book a past journey")

    if booking_data.source_station_id == booking_data.destination_station_id:
        raise HTTPException(422, "Source and destination must be different")

    seat = session.get(Seat, booking_data.seat_id)

    if seat is None or not seat.is_active:
        raise HTTPException(404, "Active seat not found")

    coach = session.get(Coach, seat.coach_id)

    if (
        coach is None
        or not coach.is_active
        or coach.train_id != journey.train_id
    ):
        raise HTTPException(
            422,
            "Seat does not belong to this journey's train",
        )

    source_stop = session.exec(
        select(TrainStop).where(
            TrainStop.train_id == journey.train_id,
            TrainStop.station_id == booking_data.source_station_id,
        )
    ).first()

    destination_stop = session.exec(
        select(TrainStop).where(
            TrainStop.train_id == journey.train_id,
            TrainStop.station_id == booking_data.destination_station_id,
        )
    ).first()

    if source_stop is None or destination_stop is None:
        raise HTTPException(
            422,
            "Source or destination is not on this train's route",
        )

    if source_stop.stop_sequence >= destination_stop.stop_sequence:
        raise HTTPException(422, "Destination must come after source")

    # Calculate actual departure datetime at the boarding station.
    if source_stop.departure_time is None:
        raise HTTPException(
            422,
            "Departure time is not configured for the source station",
        )

    departure_date = (
        journey.journey_date
        + timedelta(days=source_stop.departure_day_offset)
    )

    departure_local = datetime.combine(
        departure_date,
        source_stop.departure_time,
    ).replace(tzinfo=INDIA_TIMEZONE)

    departure_at = departure_local.astimezone(timezone.utc)

    now = datetime.now(timezone.utc)

    if departure_at <= now:
        raise HTTPException(
            422,
            "Cannot book a journey that has already departed",
        )

    # Calculate journey distance using cumulative route distances.
    distance_km = (
        destination_stop.distance_from_origin_km
        - source_stop.distance_from_origin_km
    )

    if distance_km <= 0:
        raise HTTPException(
            422,
            "Invalid journey distance configured for this route",
        )

    # Fetch the active fare rule for this coach type.
    fare_rule = session.exec(
        select(FareRule).where(
            FareRule.coach_type == coach.coach_type,
            FareRule.is_active == True,
        )
    ).first()

    if fare_rule is None:
        raise HTTPException(
            422,
            "No active fare rule configured for this coach type",
        )

    # Calculate and round the fare using Decimal arithmetic.
    distance_fare = (
        fare_rule.per_km_rate * Decimal(distance_km)
    ).quantize(CENT, rounding=ROUND_HALF_UP)

    calculated_fare = fare_rule.base_fare + distance_fare

    total_fare = max(
        fare_rule.minimum_fare,
        calculated_fare,
    ).quantize(CENT, rounding=ROUND_HALF_UP)

    # Save a historical fare and departure snapshot.
    booking = Booking(
        pnr=secrets.token_hex(5).upper(),
        passenger_id=current_user.id,
        journey_id=journey.id,
        source_station_id=booking_data.source_station_id,
        destination_station_id=booking_data.destination_station_id,
        source_sequence=source_stop.stop_sequence,
        destination_sequence=destination_stop.stop_sequence,
        coach_type=coach.coach_type,
        distance_km=distance_km,
        base_fare=fare_rule.base_fare,
        per_km_rate=fare_rule.per_km_rate,
        minimum_fare=fare_rule.minimum_fare,
        distance_fare=distance_fare,
        total_fare=total_fare,
        departure_at=departure_at,
        status=BookingStatus.CONFIRMED,
        created_at=now,
    )

    session.add(booking)

    try:
        session.flush()

        journey_seat = JourneySeat(
            journey_id=journey.id,
            booking_id=booking.id,
            seat_id=seat.id,
            start_sequence=source_stop.stop_sequence,
            end_sequence=destination_stop.stop_sequence,
            status=JourneySeatStatus.BOOKED,
        )

        session.add(journey_seat)
        session.commit()
        session.refresh(booking)

    except IntegrityError as exc:
        session.rollback()

        error_text = str(exc).lower()

        if "overlapping journey segment" in error_text:
            raise HTTPException(
                status_code=409,
                detail="Seat is already booked for an overlapping journey segment",
            )

        raise HTTPException(
            status_code=409,
            detail="Booking could not be completed due to a database conflict",
        )

    return BookingConfirmation(
        **BookingRead.model_validate(booking).model_dump(),
        seat_id=seat.id,
    )


@router.get("/my", response_model=list[BookingRead])
def get_my_bookings(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    statement = (
        select(Booking)
        .where(Booking.passenger_id == current_user.id)
        .order_by(Booking.created_at.desc())
    )

    return session.exec(statement).all()


@router.get("/{booking_id}", response_model=BookingConfirmation)
def get_booking(
    booking_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    booking = session.get(Booking, booking_id)

    if booking is None or booking.passenger_id != current_user.id:
        raise HTTPException(404, "Booking not found")

    journey_seat = session.exec(
        select(JourneySeat).where(
            JourneySeat.booking_id == booking.id,
        )
    ).first()

    if journey_seat is None:
        raise HTTPException(404, "Seat reservation not found")

    return BookingConfirmation(
        **BookingRead.model_validate(booking).model_dump(),
        seat_id=journey_seat.seat_id,
    )



@router.patch("/{booking_id}/cancel", response_model=BookingRead)
def cancel_booking(
    booking_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    booking = session.get(Booking, booking_id)

    if booking is None or booking.passenger_id != current_user.id:
        raise HTTPException(404, "Booking not found")

    if booking.status == BookingStatus.CANCELLED:
        raise HTTPException(409, "Booking is already cancelled")

    if booking.total_fare is None or booking.departure_at is None:
        raise HTTPException(
            422,
            "Booking does not contain the required fare or departure snapshot",
        )

    now = datetime.now(timezone.utc)

    try:
        refund_amount, cancellation_charge = calculate_refund(
            total_fare=booking.total_fare,
            departure_at=booking.departure_at,
            now=now,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        )

    journey_seats = session.exec(
        select(JourneySeat).where(
            JourneySeat.booking_id == booking.id,
            JourneySeat.status == JourneySeatStatus.BOOKED,
        )
    ).all()

    # Update booking cancellation and refund details.
    booking.status = BookingStatus.CANCELLED
    booking.refund_amount = refund_amount
    booking.cancellation_charge = cancellation_charge
    booking.cancelled_at = now

    # Release all booked seat segments.
    for journey_seat in journey_seats:
        journey_seat.status = JourneySeatStatus.CANCELLED
        session.add(journey_seat)

    session.add(booking)

    try:
        session.commit()
        session.refresh(booking)
    except Exception:
        session.rollback()
        raise

    return booking



@router.get("/pnr/{pnr}", response_model=PNRStatusRead)
def check_pnr_status(
    pnr: str,
    session: Session = Depends(get_session),
):
    normalized_pnr = pnr.strip().upper()

    if len(normalized_pnr) != 10:
        raise HTTPException(422, "Invalid PNR format")

    booking = session.exec(
        select(Booking).where(Booking.pnr == normalized_pnr)
    ).first()

    if booking is None:
        raise HTTPException(404, "PNR not found")

    return PNRStatusRead.model_validate(booking)