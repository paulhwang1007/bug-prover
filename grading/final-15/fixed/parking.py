"""Parking fees. All amounts are in cents."""

from datetime import timedelta

HOURLY_RATE = 200
FREE_SECONDS = 10 * 60


def parking_fee(entered, left):
    """Return the fee for a stay between two datetimes, in cents.

    Raises ValueError if the car left before it entered.
    """
    if left < entered:
        raise ValueError("a car cannot leave before it enters")
    seconds = (left - entered) // timedelta(seconds=1)
    if seconds <= FREE_SECONDS:
        return 0
    started_hours = -(-seconds // 3600)
    return started_hours * HOURLY_RATE
