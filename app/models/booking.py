
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum

from sqlalchemy import CheckConstraint, DateTime, Numeric
from sqlmodel import Field, SQLModel

from app.models.coach import CoachType


class BookingStatus(str, Enum):
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"


class Booking(SQLModel, table=True):
    __tablename__ = "bookings"

    __table_args__ = (
        CheckConstraint(
            "source_sequence < destination_sequence",
            name="ck_booking_valid_route",
        ),
        CheckConstraint(
            "refund_amount IS NULL OR refund_amount >= 0",
            name="ck_booking_refund_nonnegative",
        ),
        CheckConstraint(
            "cancellation_charge IS NULL OR cancellation_charge >= 0",
            name="ck_booking_cancellation_charge_nonnegative",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    pnr: str = Field(max_length=10, unique=True, index=True)

    passenger_id: int = Field(foreign_key="users.id", index=True)
    journey_id: int = Field(foreign_key="journeys.id", index=True)

    source_station_id: int = Field(foreign_key="stations.id")
    destination_station_id: int = Field(foreign_key="stations.id")

    source_sequence: int
    destination_sequence: int

    # Historical fare snapshot
    coach_type: CoachType | None = Field(default=None)
    distance_km: int | None = Field(default=None)

    base_fare: Decimal | None = Field(
        default=None,
        sa_type=Numeric(10, 2),
    )
    per_km_rate: Decimal | None = Field(
        default=None,
        sa_type=Numeric(10, 2),
    )
    minimum_fare: Decimal | None = Field(
        default=None,
        sa_type=Numeric(10, 2),
    )
    distance_fare: Decimal | None = Field(
        default=None,
        sa_type=Numeric(10, 2),
    )
    total_fare: Decimal | None = Field(
        default=None,
        sa_type=Numeric(10, 2),
    )

    # Departure snapshot
    departure_at: datetime | None = Field(
        default=None,
        sa_type=DateTime(timezone=True),
    )

    # Cancellation and refund details
    refund_amount: Decimal | None = Field(
        default=None,
        sa_type=Numeric(10, 2),
    )
    cancellation_charge: Decimal | None = Field(
        default=None,
        sa_type=Numeric(10, 2),
    )
    cancelled_at: datetime | None = Field(
        default=None,
        sa_type=DateTime(timezone=True),
    )

    status: BookingStatus = Field(default=BookingStatus.CONFIRMED)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
