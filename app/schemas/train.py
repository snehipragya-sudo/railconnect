from pydantic import BaseModel, ConfigDict, Field

from app.models.train import TrainType


class TrainCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    train_number: str = Field(min_length=1, max_length=10)
    name: str = Field(min_length=2, max_length=100)
    train_type: TrainType


class TrainUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    train_number: str | None = Field(default=None, min_length=1, max_length=10)
    name: str | None = Field(default=None, min_length=2, max_length=100)
    train_type: TrainType | None = None


class TrainRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    train_number: str
    name: str
    train_type: TrainType
    is_active: bool