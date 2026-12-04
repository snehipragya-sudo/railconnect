from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.models.journey import JourneyStatus


class JourneyCreate(BaseModel):
    train_id: int = Field(gt=0)
    journey_date: date


class JourneyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    train_id: int
    journey_date: date
    status: JourneyStatus