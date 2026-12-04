
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.api.dependencies import require_admin
from app.db.session import get_session
from app.models.journey import Journey, JourneyStatus
from app.models.train import Train
from app.models.user import User
from app.schemas.journey import JourneyCreate, JourneyRead
from app.models.seat import Seat
from app.models.station import Station
from app.models.train_stop import TrainStop
from app.models.booking import Booking, BookingStatus
from app.models.journey_seat import JourneySeat, JourneySeatStatus

from app.schemas.availability import (
    AvailableSeatRead,
    JourneyAvailabilityRead,
)

from decimal import Decimal, ROUND_HALF_UP

from app.models.coach import Coach, CoachType
from app.models.fare_rule import FareRule
from app.schemas.fare_quote import FareQuoteRead

router = APIRouter(prefix="/journeys", tags=["Journeys"])


# CREATE JOURNEY — ADMIN ONLY
@router.post(
    "/",
    response_model=JourneyRead,
    status_code=status.HTTP_201_CREATED,
)
def create_journey(
    journey_data: JourneyCreate,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    if journey_data.journey_date < date.today():
        raise HTTPException(
            status_code=422,
            detail="Journey date cannot be in the past",
        )

    train = session.get(Train, journey_data.train_id)

    if train is None or not train.is_active:
        raise HTTPException(
            status_code=404,
            detail="Active train not found",
        )

    journey = Journey(**journey_data.model_dump())

    session.add(journey)

    try:
        session.commit()
        session.refresh(journey)
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="Journey already exists for this train and date",
        )

    return journey


# LIST JOURNEYS — PUBLIC
@router.get("/", response_model=list[JourneyRead])
def get_journeys(
    train_id: int | None = Query(default=None, gt=0),
    journey_date: date | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    session: Session = Depends(get_session),
):
    statement = select(Journey).where(
        Journey.status == JourneyStatus.SCHEDULED
    )

    if train_id is not None:
        statement = statement.where(Journey.train_id == train_id)

    if journey_date is not None:
        statement = statement.where(Journey.journey_date == journey_date)

    statement = statement.order_by(Journey.journey_date).offset(offset).limit(limit)

    return session.exec(statement).all()


# GET JOURNEY BY ID — PUBLIC
@router.get("/{journey_id}", response_model=JourneyRead)
def get_journey(
    journey_id: int,
    session: Session = Depends(get_session),
):
    journey = session.get(Journey, journey_id)

    if journey is None or journey.status != JourneyStatus.SCHEDULED:
        raise HTTPException(
            status_code=404,
            detail="Journey not found",
        )

    return journey


# CANCEL JOURNEY — ADMIN ONLY

@router.patch("/{journey_id}/cancel", response_model=JourneyRead)
def cancel_journey(
    journey_id: int,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    journey = session.get(Journey, journey_id)

    if journey is None:
        raise HTTPException(
            status_code=404,
            detail="Journey not found",
        )

    if journey.status == JourneyStatus.CANCELLED:
        raise HTTPException(
            status_code=409,
            detail="Journey is already cancelled",
        )

    # Fetch all confirmed bookings for this journey.
    bookings = session.exec(
        select(Booking).where(
            Booking.journey_id == journey_id,
            Booking.status == BookingStatus.CONFIRMED,
        )
    ).all()

    # Validate all refunds before changing any records.
    for booking in bookings:
        if booking.total_fare is None:
            raise HTTPException(
                status_code=409,
                detail=f"Booking {booking.id} has no fare snapshot",
            )

    cancellation_time = datetime.now(timezone.utc)

    try:
        # Cancel the journey.
        journey.status = JourneyStatus.CANCELLED

        # Full refund for every confirmed booking.
        for booking in bookings:
            booking.status = BookingStatus.CANCELLED
            booking.refund_amount = booking.total_fare
            booking.cancellation_charge = Decimal("0.00")
            booking.cancelled_at = cancellation_time

        # Release every booked seat belonging to this journey.
        booked_seats = session.exec(
            select(JourneySeat).where(
                JourneySeat.journey_id == journey_id,
                JourneySeat.status == JourneySeatStatus.BOOKED,
            )
        ).all()

        for journey_seat in booked_seats:
            journey_seat.status = JourneySeatStatus.CANCELLED

        # All changes succeed or none of them do.
        session.commit()
        session.refresh(journey)

    except Exception:
        session.rollback()
        raise

    return journey


# CHECK SEAT AVAILABILITY — PUBLIC
@router.get(
    "/{journey_id}/availability",
    response_model=JourneyAvailabilityRead,
)
def get_journey_availability(
    journey_id: int,
    source_station_id: int = Query(gt=0),
    destination_station_id: int = Query(gt=0),
    session: Session = Depends(get_session),
):
    journey = session.get(Journey, journey_id)

    if journey is None or journey.status != JourneyStatus.SCHEDULED:
        raise HTTPException(
            status_code=404,
            detail="Scheduled journey not found",
        )

    source_station = session.get(Station, source_station_id)
    destination_station = session.get(Station, destination_station_id)

    if (
        source_station is None
        or not source_station.is_active
        or destination_station is None
        or not destination_station.is_active
    ):
        raise HTTPException(
            status_code=404,
            detail="Active source or destination station not found",
        )

    source_stop = session.exec(
        select(TrainStop).where(
            TrainStop.train_id == journey.train_id,
            TrainStop.station_id == source_station_id,
        )
    ).first()

    destination_stop = session.exec(
        select(TrainStop).where(
            TrainStop.train_id == journey.train_id,
            TrainStop.station_id == destination_station_id,
        )
    ).first()

    if source_stop is None or destination_stop is None:
        raise HTTPException(
            status_code=422,
            detail="Source or destination is not on this train's route",
        )

    if source_stop.stop_sequence >= destination_stop.stop_sequence:
        raise HTTPException(
            status_code=422,
            detail="Source must come before destination",
        )

    booked_seats = session.exec(
        select(JourneySeat).where(
            JourneySeat.journey_id == journey_id,
            JourneySeat.status == JourneySeatStatus.BOOKED,
        )
    ).all()

    unavailable_seat_ids = {
        reservation.seat_id
        for reservation in booked_seats
        if (
            source_stop.stop_sequence < reservation.end_sequence
            and reservation.start_sequence < destination_stop.stop_sequence
        )
    }

    seat_rows = session.exec(
        select(Seat, Coach)
        .join(Coach, Seat.coach_id == Coach.id)
        .where(
            Coach.train_id == journey.train_id,
            Coach.is_active == True,
            Seat.is_active == True,
        )
        .order_by(Coach.coach_number, Seat.seat_number)
    ).all()

    available_seats = [
        AvailableSeatRead(
            seat_id=seat.id,
            coach_id=coach.id,
            coach_number=coach.coach_number,
            coach_type=coach.coach_type,
            seat_number=seat.seat_number,
            berth_type=seat.berth_type,
        )
        for seat, coach in seat_rows
        if seat.id not in unavailable_seat_ids
    ]

    return JourneyAvailabilityRead(
        journey_id=journey_id,
        source_station_id=source_station_id,
        destination_station_id=destination_station_id,
        source_sequence=source_stop.stop_sequence,
        destination_sequence=destination_stop.stop_sequence,
        total_available_seats=len(available_seats),
        available_seats=available_seats,
    )


# CALCULATE JOURNEY FARE — PUBLIC
@router.get(
    "/{journey_id}/fare-quote",
    response_model=FareQuoteRead,
)
def get_journey_fare_quote(
    journey_id: int,
    source_station_id: int = Query(gt=0),
    destination_station_id: int = Query(gt=0),
    coach_type: CoachType = Query(),
    session: Session = Depends(get_session),
):
    journey = session.get(Journey, journey_id)

    if journey is None or journey.status != JourneyStatus.SCHEDULED:
        raise HTTPException(
            status_code=404,
            detail="Scheduled journey not found",
        )

    source_station = session.get(Station, source_station_id)
    destination_station = session.get(Station, destination_station_id)

    if (
        source_station is None
        or not source_station.is_active
        or destination_station is None
        or not destination_station.is_active
    ):
        raise HTTPException(
            status_code=404,
            detail="Active source or destination station not found",
        )

    source_stop = session.exec(
        select(TrainStop).where(
            TrainStop.train_id == journey.train_id,
            TrainStop.station_id == source_station_id,
        )
    ).first()

    destination_stop = session.exec(
        select(TrainStop).where(
            TrainStop.train_id == journey.train_id,
            TrainStop.station_id == destination_station_id,
        )
    ).first()

    if source_stop is None or destination_stop is None:
        raise HTTPException(
            status_code=422,
            detail="Source or destination is not on this train's route",
        )

    if source_stop.stop_sequence >= destination_stop.stop_sequence:
        raise HTTPException(
            status_code=422,
            detail="Source must come before destination",
        )

    distance_km = (
        destination_stop.distance_from_origin_km
        - source_stop.distance_from_origin_km
    )

    if distance_km <= 0:
        raise HTTPException(
            status_code=422,
            detail="Invalid route distance for this journey segment",
        )

    coach_exists = session.exec(
        select(Coach).where(
            Coach.train_id == journey.train_id,
            Coach.coach_type == coach_type,
            Coach.is_active == True,
        )
    ).first()

    if coach_exists is None:
        raise HTTPException(
            status_code=404,
            detail="Requested coach type is not available on this train",
        )

    fare_rule = session.exec(
        select(FareRule).where(
            FareRule.coach_type == coach_type,
            FareRule.is_active == True,
        )
    ).first()

    if fare_rule is None:
        raise HTTPException(
            status_code=404,
            detail="Active fare rule not found for this coach type",
        )

    distance_fare = (
        fare_rule.per_km_rate * Decimal(distance_km)
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    calculated_fare = fare_rule.base_fare + distance_fare

    total_fare = max(
        fare_rule.minimum_fare,
        calculated_fare,
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    return FareQuoteRead(
        journey_id=journey.id,
        source_station_id=source_station_id,
        destination_station_id=destination_station_id,
        coach_type=coach_type,
        distance_km=distance_km,
        base_fare=fare_rule.base_fare,
        per_km_rate=fare_rule.per_km_rate,
        minimum_fare=fare_rule.minimum_fare,
        distance_fare=distance_fare,
        total_fare=total_fare,
    )
