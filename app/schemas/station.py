from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.station import Station


class StationCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    station_code: str = Field(min_length=2, max_length=10)
    name: str = Field(min_length=2, max_length=100)
    city: str = Field(min_length=2, max_length=100)
    state: str = Field(min_length=2, max_length=100)

    @field_validator("station_code", mode="before")
    @classmethod
    def normalize_station_code(cls, value):
        if isinstance(value, str):
            return value.strip().upper()
        return value


class StationUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    station_code: str | None = Field(default=None, min_length=2, max_length=10)
    name: str | None = Field(default=None, min_length=2, max_length=100)
    city: str | None = Field(default=None, min_length=2, max_length=100)
    state: str | None = Field(default=None, min_length=2, max_length=100)

    @field_validator("station_code", mode="before")
    @classmethod
    def normalize_station_code(cls, value):
        if isinstance(value, str):
            return value.strip().upper()
        return value


class StationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    station_code: str
    name: str
    city: str
    state: str
    is_active: bool