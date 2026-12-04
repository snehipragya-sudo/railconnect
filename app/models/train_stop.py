
from datetime import time

from sqlalchemy import CheckConstraint, UniqueConstraint
from sqlmodel import Field, SQLModel


class TrainStop(SQLModel, table=True):
    __tablename__ = "train_stops"

    __table_args__ = (
        UniqueConstraint(
            "train_id",
            "stop_sequence",
            name="uq_train_stop_sequence",
        ),
        CheckConstraint(
            "stop_sequence > 0",
            name="ck_train_stop_sequence_positive",
        ),
        CheckConstraint(
            "arrival_time IS NOT NULL OR departure_time IS NOT NULL",
            name="ck_train_stop_has_time",
        ),
        CheckConstraint(
            "distance_from_origin_km >= 0",
            name="ck_train_stop_distance_nonnegative",
        ),
        CheckConstraint(
            "arrival_day_offset >= 0",
            name="ck_train_stop_arrival_day_offset_nonnegative",
        ),
        CheckConstraint(
            "departure_day_offset >= 0",
            name="ck_train_stop_departure_day_offset_nonnegative",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)

    train_id: int = Field(foreign_key="trains.id", index=True)
    station_id: int = Field(foreign_key="stations.id", index=True)

    stop_sequence: int
    distance_from_origin_km: int = Field(default=0, ge=0)

    arrival_time: time | None = Field(default=None)
    arrival_day_offset: int = Field(default=0, ge=0)

    departure_time: time | None = Field(default=None)
    departure_day_offset: int = Field(default=0, ge=0)
