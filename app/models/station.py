
from sqlmodel import Field, SQLModel


class Station(SQLModel, table=True):
    __tablename__ = "stations"

    id: int | None = Field(default=None, primary_key=True)

    station_code: str = Field(
        unique=True,
        index=True,
        max_length=10,
    )

    name: str = Field(max_length=100)

    city: str = Field(max_length=100)

    state: str = Field(max_length=100)

    is_active: bool = Field(default=True)
