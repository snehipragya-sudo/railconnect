
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func
from sqlmodel import Session, select

from app.api.dependencies import require_admin
from app.db.session import get_session
from app.models.train import Train
from app.models.coach import Coach
from app.models.seat import Seat
from app.models.user import User
from app.schemas.coach import CoachCreate, CoachRead
from app.schemas.seat import SeatCreate, SeatRead


router = APIRouter(tags=["Coaches & Seats"])


# CREATE COACH — ADMIN ONLY
@router.post(
    "/trains/{train_id}/coaches",
    response_model=CoachRead,
    status_code=status.HTTP_201_CREATED,
)
def create_coach(
    train_id: int,
    coach_data: CoachCreate,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    train = session.get(Train, train_id)

    if train is None or not train.is_active:
        raise HTTPException(404, detail="Active train not found")

    coach = Coach(train_id=train_id, **coach_data.model_dump())

    session.add(coach)

    try:
        session.commit()
        session.refresh(coach)
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            409,
            detail="Coach number already exists for this train",
        )

    return coach


# LIST COACHES — PUBLIC
@router.get(
    "/trains/{train_id}/coaches",
    response_model=list[CoachRead],
)
def get_coaches(
    train_id: int,
    session: Session = Depends(get_session),
):
    train = session.get(Train, train_id)

    if train is None or not train.is_active:
        raise HTTPException(404, detail="Train not found")

    statement = (
        select(Coach)
        .where(
            Coach.train_id == train_id,
            Coach.is_active.is_(True),
        )
        .order_by(Coach.coach_number)
    )

    return session.exec(statement).all()


# CREATE SEAT — ADMIN ONLY
@router.post(
    "/coaches/{coach_id}/seats",
    response_model=SeatRead,
    status_code=status.HTTP_201_CREATED,
)
def create_seat(
    coach_id: int,
    seat_data: SeatCreate,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    coach = session.get(Coach, coach_id)

    if coach is None or not coach.is_active:
        raise HTTPException(404, detail="Active coach not found")

    if seat_data.seat_number > coach.capacity:
        raise HTTPException(
            422,
            detail="Seat number cannot exceed coach capacity",
        )

    seat_count = session.exec(
        select(func.count(Seat.id)).where(Seat.coach_id == coach_id)
    ).one()

    if seat_count >= coach.capacity:
        raise HTTPException(
            409,
            detail="Coach has reached its seat capacity",
        )

    seat = Seat(coach_id=coach_id, **seat_data.model_dump())

    session.add(seat)

    try:
        session.commit()
        session.refresh(seat)
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            409,
            detail="Seat number already exists in this coach",
        )

    return seat


# LIST SEATS — PUBLIC
@router.get(
    "/coaches/{coach_id}/seats",
    response_model=list[SeatRead],
)
def get_seats(
    coach_id: int,
    session: Session = Depends(get_session),
):
    coach = session.get(Coach, coach_id)

    if coach is None or not coach.is_active:
        raise HTTPException(404, detail="Coach not found")

    statement = (
        select(Seat)
        .where(
            Seat.coach_id == coach_id,
            Seat.is_active.is_(True),
        )
        .order_by(Seat.seat_number)
    )

    return session.exec(statement).all()
