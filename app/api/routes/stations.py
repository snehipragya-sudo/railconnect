from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.api.dependencies import require_admin
from app.db.session import get_session
from app.models.station import Station
from app.models.user import User
from app.schemas.station import StationCreate, StationRead, StationUpdate


router = APIRouter(
    prefix="/stations",
    tags=["Stations"],
)


# CREATE STATION — ADMIN ONLY
@router.post(
    "/",
    response_model=StationRead,
    status_code=status.HTTP_201_CREATED,
)
def create_station(
    station_data: StationCreate,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    existing_station = session.exec(
        select(Station).where(
            Station.station_code == station_data.station_code
        )
    ).first()

    if existing_station:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Station code already exists",
        )

    station = Station(**station_data.model_dump())

    session.add(station)

    try:
        session.commit()
        session.refresh(station)
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Station code already exists",
        )

    return station


# LIST ACTIVE STATIONS — PUBLIC
@router.get(
    "/",
    response_model=list[StationRead],
)
def get_stations(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    session: Session = Depends(get_session),
):
    statement = (
        select(Station)
        .where(Station.is_active.is_(True))
        .order_by(Station.station_code)
        .offset(offset)
        .limit(limit)
    )

    return session.exec(statement).all()


# GET ONE STATION — PUBLIC
@router.get(
    "/{station_id}",
    response_model=StationRead,
)
def get_station(
    station_id: int,
    session: Session = Depends(get_session),
):
    station = session.get(Station, station_id)

    if station is None or not station.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Station not found",
        )

    return station


# UPDATE STATION — ADMIN ONLY
@router.patch(
    "/{station_id}",
    response_model=StationRead,
)
def update_station(
    station_id: int,
    station_data: StationUpdate,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    station = session.get(Station, station_id)

    if station is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Station not found",
        )

    update_data = station_data.model_dump(
        exclude_unset=True,
        exclude_none=True,
    )

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No update data provided",
        )

    if (
        "station_code" in update_data
        and update_data["station_code"] != station.station_code
    ):
        existing_station = session.exec(
            select(Station).where(
                Station.station_code == update_data["station_code"]
            )
        ).first()

        if existing_station:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Station code already exists",
            )

    for field, value in update_data.items():
        setattr(station, field, value)

    try:
        session.add(station)
        session.commit()
        session.refresh(station)
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Station code already exists",
        )

    return station


# DEACTIVATE STATION — ADMIN ONLY
@router.patch(
    "/{station_id}/deactivate",
    response_model=StationRead,
)
def deactivate_station(
    station_id: int,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    station = session.get(Station, station_id)

    if station is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Station not found",
        )

    if not station.is_active:
        return station

    station.is_active = False

    session.add(station)
    session.commit()
    session.refresh(station)

    return station