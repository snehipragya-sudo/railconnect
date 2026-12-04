
from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


class RevokedToken(SQLModel, table=True):
    __tablename__ = "revoked_tokens"

    id: int | None = Field(default=None, primary_key=True)

    jti: str = Field(
        unique=True,
        index=True,
        max_length=36,
    )

    expires_at: datetime = Field(
        index=True,
    )

    revoked_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
