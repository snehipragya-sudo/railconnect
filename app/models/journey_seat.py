from enum import Enum

from sqlalchemy import CheckConstraint, Index
from sqlmodel import Field, SQLModel


class JourneySeatStatus(str, Enum):
    BOOKED = "BOOKED"
    CANCELLED = "CANCELLED"


class JourneySeat(SQLModel, table=True):
    __tablename__ = "journey_seats"
    __table_args__ = (
        CheckConstraint(
            "start_sequence < end_sequence",
            name="ck_journey_seat_valid_segment",
        ),
        Index(
            "ix_journey_seat_lookup",
            "journey_id",
            "seat_id",
            "status",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)

    journey_id: int = Field(foreign_key="journeys.id", index=True)
    booking_id: int = Field(foreign_key="bookings.id", index=True)
    seat_id: int = Field(foreign_key="seats.id", index=True)

    start_sequence: int
    end_sequence: int

    status: JourneySeatStatus = Field(default=JourneySeatStatus.BOOKED)