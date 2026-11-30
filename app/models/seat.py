
from enum import Enum

from sqlalchemy import CheckConstraint, UniqueConstraint
from sqlmodel import Field, SQLModel


class BerthType(str, Enum):
    LOWER = "LOWER"
    MIDDLE = "MIDDLE"
    UPPER = "UPPER"
    SIDE_LOWER = "SIDE_LOWER"
    SIDE_UPPER = "SIDE_UPPER"
    WINDOW = "WINDOW"
    AISLE = "AISLE"


class Seat(SQLModel, table=True):
    __tablename__ = "seats"

    __table_args__ = (
        UniqueConstraint(
            "coach_id",
            "seat_number",
            name="uq_coach_seat_number",
        ),
        CheckConstraint(
            "seat_number > 0",
            name="ck_seat_number_positive",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)

    coach_id: int = Field(
        foreign_key="coaches.id",
        index=True,
    )

    seat_number: int

    berth_type: BerthType

    is_active: bool = Field(default=True)
