"""Monetary policy for maintained construction accounting."""

from decimal import Decimal, ROUND_HALF_UP


def dollars_to_cents(amount: float) -> int:
    """Round a dollar charge half up to integer cents.

    Use the decimal representation of the calculated charge to match the
    shared validator's historical conversion.
    """
    return int(Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) * 100)
