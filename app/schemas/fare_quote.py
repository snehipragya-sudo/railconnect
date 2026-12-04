
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.models.coach import CoachType


class FareQuoteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    journey_id: int
    source_station_id: int
    destination_station_id: int
    coach_type: CoachType

    distance_km: int

    base_fare: Decimal
    per_km_rate: Decimal
    minimum_fare: Decimal

    distance_fare: Decimal
    total_fare: Decimal
