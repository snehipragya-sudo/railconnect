
from pydantic import BaseModel, ConfigDict, Field

from app.models.seat import BerthType


class SeatCreate(BaseModel):
    seat_number: int = Field(gt=0)
    berth_type: BerthType


class SeatRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    coach_id: int
    seat_number: int
    berth_type: BerthType
    is_active: bool
