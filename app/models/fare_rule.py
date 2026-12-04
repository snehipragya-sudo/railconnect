
from decimal import Decimal

from sqlalchemy import CheckConstraint, Numeric, UniqueConstraint
from sqlmodel import Field, SQLModel

from app.models.coach import CoachType


class FareRule(SQLModel, table=True):
    __tablename__ = "fare_rules"

    __table_args__ = (
        UniqueConstraint(
            "coach_type",
            name="uq_fare_rule_coach_type",
        ),
        CheckConstraint(
            "base_fare >= 0",
            name="ck_fare_rule_base_fare_nonnegative",
        ),
        CheckConstraint(
            "per_km_rate >= 0",
            name="ck_fare_rule_per_km_rate_nonnegative",
        ),
        CheckConstraint(
            "minimum_fare >= 0",
            name="ck_fare_rule_minimum_fare_nonnegative",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)

    coach_type: CoachType

    base_fare: Decimal = Field(
        sa_type=Numeric(10, 2),
        max_digits=10,
        decimal_places=2,
    )

    per_km_rate: Decimal = Field(
        sa_type=Numeric(10, 2),
        max_digits=10,
        decimal_places=2,
    )

    minimum_fare: Decimal = Field(
        sa_type=Numeric(10, 2),
        max_digits=10,
        decimal_places=2,
    )

    is_active: bool = Field(default=True)
