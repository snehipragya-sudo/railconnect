from datetime import datetime, timezone
from enum import Enum

from sqlmodel import Field, SQLModel


class UserRole(str, Enum):
    PASSENGER = "PASSENGER"
    ADMIN = "ADMIN"


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: int | None = Field(default=None, primary_key=True)

    full_name: str = Field(index=True, max_length=100)

    email: str = Field(
        unique=True,
        index=True,
        max_length=255,
    )

    hashed_password: str

    role: UserRole = Field(default=UserRole.PASSENGER)

    is_active: bool = Field(default=True)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
