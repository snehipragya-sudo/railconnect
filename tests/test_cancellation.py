
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.core.cancellation import calculate_refund


@pytest.fixture
def current_time():
    return datetime(2026, 12, 4, 10, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    ("hours_before_departure", "expected_refund"),
    [
        (48, Decimal("900.00")),  # 90% refund
        (24, Decimal("900.00")),  # Exactly 24 hours
        (23, Decimal("750.00")),
        (12, Decimal("750.00")),  # Exactly 12 hours
        (6, Decimal("500.00")),
        (4, Decimal("500.00")),   # Exactly 4 hours
        (3, Decimal("0.00")),
        (1, Decimal("0.00")),
    ],
)
def test_calculate_refund(
    current_time,
    hours_before_departure,
    expected_refund,
):
    departure = current_time + timedelta(
        hours=hours_before_departure
    )

    refund, charge = calculate_refund(
        Decimal("1000.00"),
        departure,
        current_time,
    )

    assert refund == expected_refund
    assert refund + charge == Decimal("1000.00")


def test_refund_rejects_already_departed_journey(current_time):
    departure = current_time - timedelta(hours=1)

    with pytest.raises(ValueError, match="already departed"):
        calculate_refund(
            Decimal("1000.00"),
            departure,
            current_time,
        )


def test_refund_rejects_zero_departure_time(current_time):
    with pytest.raises(ValueError, match="already departed"):
        calculate_refund(
            Decimal("1000.00"),
            current_time,
            current_time,
        )


def test_refund_rejects_negative_fare(current_time):
    departure = current_time + timedelta(hours=48)

    with pytest.raises(ValueError, match="cannot be negative"):
        calculate_refund(
            Decimal("-100.00"),
            departure,
            current_time,
        )


def test_refund_handles_naive_datetime():
    now = datetime(2026, 12, 4, 10, 0)
    departure = now + timedelta(hours=48)

    refund, charge = calculate_refund(
        Decimal("1000.00"),
        departure,
        now,
    )

    assert refund == Decimal("900.00")
    assert charge == Decimal("100.00")
