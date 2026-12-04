from pydantic import BaseModel

from app.models.coach import CoachType
from app.models.seat import BerthType


class AvailableSeatRead(BaseModel):
    seat_id: int
    coach_id: int
    coach_number: str
    coach_type: CoachType
    seat_number: int
    berth_type: BerthType


class JourneyAvailabilityRead(BaseModel):
    journey_id: int
    source_station_id: int
    destination_station_id: int
    source_sequence: int
    destination_sequence: int
    total_available_seats: int
    available_seats: list[AvailableSeatRead]