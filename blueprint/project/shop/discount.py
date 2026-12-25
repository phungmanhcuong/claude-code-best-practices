"""Discounts of the shop."""

from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def percent_off(price: Decimal, percent: int) -> Decimal:
    """The discount in money: `percent` of `price`, rounded half up to the cent."""
    if not 0 <= percent <= 100:
        raise ValueError("percent must be 0 to 100")
    return (price * percent / 100).quantize(CENT, ROUND_HALF_UP)
