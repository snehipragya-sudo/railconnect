from datetime import time

from pydantic import BaseModel, ConfigDict, Field, model_validator


class TrainStopCreate(BaseModel):
    station_id: int = Field(gt=0)
    stop_sequence: int = Field(gt=0)
    arrival_time: time | None = None
    departure_time: time | None = None

    @model_validator(mode="after")
    def validate_stop_time(self):
        if self.arrival_time is None and self.departure_time is None:
            raise ValueError("At least one arrival or departure time is required")
        return self


class TrainStopUpdate(BaseModel):
    station_id: int | None = Field(default=None, gt=0)
    stop_sequence: int | None = Field(default=None, gt=0)
    arrival_time: time | None = None
    departure_time: time | None = None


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
    arrival_time: time | None
    departure_time: time | None