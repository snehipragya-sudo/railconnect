from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.api.dependencies import require_admin
from app.db.session import get_session
from app.models.train import Train
from app.models.station import Station
from app.models.train_stop import TrainStop
from app.models.user import User
from app.schemas.train_stop import (
    TrainStopCreate,
    TrainStopRead,
    TrainStopUpdate,
)


router = APIRouter(
    prefix="/trains",
    tags=["Train Stops"],
)


def build_stop_response(stop: TrainStop, station: Station):
    return {
        "id": stop.id,
        "train_id": stop.train_id,
        "station_id": stop.station_id,
        "station_code": station.station_code,
        "station_name": station.name,
        "city": station.city,
        "state": station.state,
        "stop_sequence": stop.stop_sequence,
        "arrival_time": stop.arrival_time,
        "departure_time": stop.departure_time,
    }


# ADD STOP TO TRAIN — ADMIN ONLY
@router.post(
    "/{train_id}/stops",
    response_model=TrainStopRead,
    status_code=status.HTTP_201_CREATED,
)
def add_train_stop(
    train_id: int,
    stop_data: TrainStopCreate,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    train = session.get(Train, train_id)

    if train is None or not train.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active train not found",
        )

    station = session.get(Station, stop_data.station_id)

    if station is None or not station.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active station not found",
        )

    existing_stop = session.exec(
        select(TrainStop).where(
            TrainStop.train_id == train_id,
            TrainStop.stop_sequence == stop_data.stop_sequence,
        )
    ).first()

    if existing_stop:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Stop sequence already exists for this train",
        )

    stop = TrainStop(
        train_id=train_id,
        **stop_data.model_dump(),
    )

    session.add(stop)

    try:
        session.commit()
        session.refresh(stop)
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not add stop. Check sequence and time values.",
        )

    return build_stop_response(stop, station)


# VIEW COMPLETE TRAIN ROUTE — PUBLIC
@router.get(
    "/{train_id}/stops",
    response_model=list[TrainStopRead],
)
def get_train_stops(
    train_id: int,
    session: Session = Depends(get_session),
):
    train = session.get(Train, train_id)

    if train is None or not train.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Train not found",
        )

    statement = (
        select(TrainStop, Station)
        .join(Station, TrainStop.station_id == Station.id)
        .where(TrainStop.train_id == train_id)
        .order_by(TrainStop.stop_sequence)
    )

    results = session.exec(statement).all()

    return [
        build_stop_response(stop, station)
        for stop, station in results
    ]


# UPDATE TRAIN STOP — ADMIN ONLY
@router.patch(
    "/{train_id}/stops/{stop_id}",
    response_model=TrainStopRead,
)
def update_train_stop(
    train_id: int,
    stop_id: int,
    stop_data: TrainStopUpdate,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    train = session.get(Train, train_id)

    if train is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Train not found",
        )

    stop = session.get(TrainStop, stop_id)

    if stop is None or stop.train_id != train_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Train stop not found",
        )

    update_data = stop_data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No update data provided",
        )

    # Required foreign-key and sequence fields cannot be null.
    if (
        "station_id" in update_data
        and update_data["station_id"] is None
    ) or (
        "stop_sequence" in update_data
        and update_data["stop_sequence"] is None
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Station ID and stop sequence cannot be null",
        )

    new_station_id = update_data.get("station_id", stop.station_id)
    new_arrival = update_data.get("arrival_time", stop.arrival_time)
    new_departure = update_data.get("departure_time", stop.departure_time)

    if new_arrival is None and new_departure is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one arrival or departure time is required",
        )

    station = session.get(Station, new_station_id)

    if station is None or not station.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active station not found",
        )

    new_sequence = update_data.get("stop_sequence", stop.stop_sequence)

    if new_sequence != stop.stop_sequence:
        existing_stop = session.exec(
            select(TrainStop).where(
                TrainStop.train_id == train_id,
                TrainStop.stop_sequence == new_sequence,
                TrainStop.id != stop_id,
            )
        ).first()

        if existing_stop:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Stop sequence already exists for this train",
            )

    for field, value in update_data.items():
        setattr(stop, field, value)

    session.add(stop)

    try:
        session.commit()
        session.refresh(stop)
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not update stop. Check sequence and time values.",
        )

    return build_stop_response(stop, station)


# DELETE TRAIN STOP — ADMIN ONLY
@router.delete(
    "/{train_id}/stops/{stop_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_train_stop(
    train_id: int,
    stop_id: int,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    train = session.get(Train, train_id)

    if train is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Train not found",
        )

    stop = session.get(TrainStop, stop_id)

    if stop is None or stop.train_id != train_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Train stop not found",
        )

    session.delete(stop)
    session.commit()

    return None