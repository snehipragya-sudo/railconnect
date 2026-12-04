
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.booking import BookingStatus
from app.models.coach import CoachType


class BookingCreate(BaseModel):
    journey_id: int = Field(gt=0)
    source_station_id: int = Field(gt=0)
    destination_station_id: int = Field(gt=0)
    seat_id: int = Field(gt=0)


class BookingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pnr: str
    passenger_id: int
    journey_id: int
    source_station_id: int
    destination_station_id: int
    source_sequence: int
    destination_sequence: int

    coach_type: CoachType | None
    distance_km: int | None

    base_fare: Decimal | None
    per_km_rate: Decimal | None
    minimum_fare: Decimal | None
    distance_fare: Decimal | None
    total_fare: Decimal | None

    departure_at: datetime | None
    refund_amount: Decimal | None
    cancellation_charge: Decimal | None
    cancelled_at: datetime | None

    status: BookingStatus
    created_at: datetime


class BookingConfirmation(BookingRead):
    seat_id: int
