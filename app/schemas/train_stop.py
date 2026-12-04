
from datetime import time

from pydantic import BaseModel, ConfigDict, Field, model_validator


class TrainStopCreate(BaseModel):
    station_id: int = Field(gt=0)
    stop_sequence: int = Field(gt=0)
    distance_from_origin_km: int = Field(ge=0)

    arrival_time: time | None = None
    arrival_day_offset: int = Field(default=0, ge=0)

    departure_time: time | None = None
    departure_day_offset: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def validate_stop_time(self):
        if self.arrival_time is None and self.departure_time is None:
            raise ValueError(
                "At least one arrival or departure time is required"
            )

        if self.arrival_time is None and self.arrival_day_offset != 0:
            raise ValueError(
                "Arrival day offset requires an arrival time"
            )

        if self.departure_time is None and self.departure_day_offset != 0:
            raise ValueError(
                "Departure day offset requires a departure time"
            )

        return self


class TrainStopUpdate(BaseModel):
    station_id: int | None = Field(default=None, gt=0)
    stop_sequence: int | None = Field(default=None, gt=0)
    distance_from_origin_km: int | None = Field(default=None, ge=0)

    arrival_time: time | None = None
    arrival_day_offset: int | None = Field(default=None, ge=0)

    departure_time: time | None = None
    departure_day_offset: int | None = Field(default=None, ge=0)


class TrainStopRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    train_id: int
    station_id: int
    station_code: str
    station_name: str
    city: str
    state: str
    stop_sequence: int
    distance_from_origin_km: int

    arrival_time: time | None
    arrival_day_offset: int

    departure_time: time | None
    departure_day_offset: int
