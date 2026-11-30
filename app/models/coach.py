
from enum import Enum

from sqlalchemy import CheckConstraint, UniqueConstraint
from sqlmodel import Field, SQLModel


class CoachType(str, Enum):
    FIRST_AC = "FIRST_AC"
    SECOND_AC = "SECOND_AC"
    THIRD_AC = "THIRD_AC"
    SLEEPER = "SLEEPER"
    AC_CHAIR_CAR = "AC_CHAIR_CAR"
    EXECUTIVE_CHAIR_CAR = "EXECUTIVE_CHAIR_CAR"
    SECOND_SITTING = "SECOND_SITTING"


class Coach(SQLModel, table=True):
    __tablename__ = "coaches"

    __table_args__ = (
        UniqueConstraint(
            "train_id",
            "coach_number",
            name="uq_train_coach_number",
        ),
        CheckConstraint(
            "capacity > 0",
            name="ck_coach_capacity_positive",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)

    train_id: int = Field(
        foreign_key="trains.id",
        index=True,
    )

    coach_number: str = Field(max_length=10)

    coach_type: CoachType

    capacity: int

    is_active: bool = Field(default=True)
