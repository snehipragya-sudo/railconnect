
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
    )


    id: int | None = Field(default=None, primary_key=True)

    train_id: int = Field(
        foreign_key="trains.id",
        index=True,
    )

    station_id: int = Field(
        foreign_key="stations.id",
        index=True,
    )

    stop_sequence: int

    arrival_time: time | None = Field(default=None)

    departure_time: time | None = Field(default=None)
