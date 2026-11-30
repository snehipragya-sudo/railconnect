
from datetime import time

from pydantic import BaseModel, ConfigDict

from app.models.train import TrainType


class TrainSearchResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    train_id: int
    train_number: str
    train_name: str
    train_type: TrainType

    source_station_code: str
    source_station_name: str
    departure_time: time | None

    destination_station_code: str
    destination_station_name: str
    arrival_time: time | None
