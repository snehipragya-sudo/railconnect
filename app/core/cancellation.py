
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP


CENT = Decimal("0.01")


def calculate_refund(
    total_fare: Decimal,
    departure_at: datetime,
    now: datetime | None = None,
) -> tuple[Decimal, Decimal]:

    if total_fare < 0:
        raise ValueError("Total fare cannot be negative")

    now = now or datetime.now(timezone.utc)

    if departure_at.tzinfo is None:
        departure_at = departure_at.replace(tzinfo=timezone.utc)

    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)

    hours_before_departure = (
        departure_at - now
    ).total_seconds() / 3600

    if hours_before_departure <= 0:
        raise ValueError("Journey has already departed")

    if hours_before_departure >= 24:
        refund_percentage = Decimal("0.90")
    elif hours_before_departure >= 12:
        refund_percentage = Decimal("0.75")
    elif hours_before_departure >= 4:
        refund_percentage = Decimal("0.50")
    else:
        refund_percentage = Decimal("0.00")

    refund_amount = (
        total_fare * refund_percentage
    ).quantize(CENT, rounding=ROUND_HALF_UP)

    cancellation_charge = (
        total_fare - refund_amount
    ).quantize(CENT, rounding=ROUND_HALF_UP)

    return refund_amount, cancellation_charge
