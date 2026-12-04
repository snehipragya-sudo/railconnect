from datetime import date
from enum import Enum

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel


class JourneyStatus(str, Enum):
    SCHEDULED = "SCHEDULED"
    CANCELLED = "CANCELLED"


class Journey(SQLModel, table=True):
    __tablename__ = "journeys"
    __table_args__ = (
        UniqueConstraint("train_id", "journey_date", name="uq_train_journey_date"),
    )

    id: int | None = Field(default=None, primary_key=True)
    train_id: int = Field(foreign_key="trains.id", index=True)
    journey_date: date
    status: JourneyStatus = Field(default=JourneyStatus.SCHEDULED)