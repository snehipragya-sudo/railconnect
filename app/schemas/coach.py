
from pydantic import BaseModel, ConfigDict, Field

from app.models.coach import CoachType


class CoachCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    coach_number: str = Field(min_length=1, max_length=10)
    coach_type: CoachType
    capacity: int = Field(gt=0)


class CoachRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    train_id: int
    coach_number: str
    coach_type: CoachType
    capacity: int
    is_active: bool
