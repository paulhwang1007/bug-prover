from datetime import datetime

from parking import parking_fee


def test_stay_longer_than_a_day_is_charged_in_full():
    assert parking_fee(datetime(2026, 3, 2, 10), datetime(2026, 3, 3, 11)) == 5000
