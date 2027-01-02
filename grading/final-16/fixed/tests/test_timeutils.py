from datetime import datetime, timedelta

import pytest

from boltons.timeutils import decimal_relative_time, parse_timedelta, relative_time


def test_parse_timedelta():
    assert parse_timedelta("1d 2h 3.5m 0s") == timedelta(days=1, seconds=7410)
    assert parse_timedelta("2 weeks 1 day") == timedelta(days=15)
    assert parse_timedelta("-1.5 weeks 3m 20s") == timedelta(days=-11, seconds=43400)


def test_parse_timedelta_unknown_unit():
    with pytest.raises(ValueError):
        parse_timedelta("3 fortnights")


def test_relative_time():
    now = datetime(2026, 5, 1, 12)
    assert relative_time(now - timedelta(hours=3), now) == "3 hours ago"
    assert relative_time(now + timedelta(days=7), now, ndigits=1) == "1 week from now"


def test_decimal_relative_time():
    now = datetime(2026, 5, 1, 12)
    assert decimal_relative_time(now, now - timedelta(days=900), ndigits=1) == (-2.5, "years")
