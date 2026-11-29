
from enum import Enum
from sqlmodel import Field, SQLModel


class TrainType(str, Enum):
    RAJDHANI = "RAJDHANI"
    SHATABDI = "SHATABDI"
    DURONTO = "DURONTO"
    VANDE_BHARAT = "VANDE_BHARAT"
    SUPERFAST = "SUPERFAST"
    EXPRESS = "EXPRESS"
    PASSENGER = "PASSENGER"


class Train(SQLModel, table=True):
    __tablename__ = "trains"

    id: int | None = Field(default=None, primary_key=True)

    train_number: str = Field(
        unique=True,
        index=True,
        max_length=10,
    )

    name: str = Field(max_length=100)

    train_type: TrainType

    is_active: bool = Field(default=True)
