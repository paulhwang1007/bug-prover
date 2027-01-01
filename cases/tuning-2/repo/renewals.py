"""Renewal dates for monthly subscriptions."""

from calendar import monthrange
from datetime import date


def next_month(day):
    """Return the date one month after day, or the last day of a shorter month."""
    year, month = (day.year + 1, 1) if day.month == 12 else (day.year, day.month + 1)
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def renewal_dates(start, count):
    """Return the first `count` monthly renewal dates of a subscription.

    The start date itself is not a renewal.
    """
    dates = []
    current = start
    for _ in range(count):
        current = next_month(current)
        dates.append(current)
    return dates
