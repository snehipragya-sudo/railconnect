from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.models.booking import BookingStatus
from app.models.coach import CoachType


class PNRStatusRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    pnr: str
    status: BookingStatus
    journey_id: int

    source_station_id: int
    destination_station_id: int

    coach_type: CoachType | None
    distance_km: int | None

    base_fare: Decimal | None
    per_km_rate: Decimal | None
    minimum_fare: Decimal | None
    distance_fare: Decimal | None
    total_fare: Decimal | None

    created_at: datetime