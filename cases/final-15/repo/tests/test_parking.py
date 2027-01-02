from datetime import datetime

import pytest

from parking import parking_fee
from receipt import receipt


def test_short_stop_is_free():
    assert parking_fee(datetime(2026, 3, 2, 10, 0), datetime(2026, 3, 2, 10, 8)) == 0


def test_started_hours_are_charged():
    assert parking_fee(datetime(2026, 3, 2, 10, 0), datetime(2026, 3, 2, 12, 30)) == 600


def test_stay_past_midnight():
    assert parking_fee(datetime(2026, 3, 2, 23, 0), datetime(2026, 3, 3, 1, 0)) == 400


def test_leaving_before_entering_is_rejected():
    with pytest.raises(ValueError):
        parking_fee(datetime(2026, 3, 2, 10), datetime(2026, 3, 2, 9))


def test_receipt():
    assert receipt("AB-123", datetime(2026, 3, 2, 10), datetime(2026, 3, 2, 12)) == "AB-123: $4.00"
