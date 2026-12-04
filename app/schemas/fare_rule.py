
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.coach import CoachType


class FareRuleCreate(BaseModel):
    coach_type: CoachType
    base_fare: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    per_km_rate: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    minimum_fare: Decimal = Field(ge=0, max_digits=10, decimal_places=2)


class FareRuleUpdate(BaseModel):
    base_fare: Decimal | None = Field(
        default=None, ge=0, max_digits=10, decimal_places=2
    )
    per_km_rate: Decimal | None = Field(
        default=None, ge=0, max_digits=10, decimal_places=2
    )
    minimum_fare: Decimal | None = Field(
        default=None, ge=0, max_digits=10, decimal_places=2
    )
    is_active: bool | None = None


class FareRuleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    coach_type: CoachType
    base_fare: Decimal
    per_km_rate: Decimal
    minimum_fare: Decimal
    is_active: bool
