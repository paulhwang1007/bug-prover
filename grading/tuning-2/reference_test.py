from datetime import date

from renewals import renewal_dates


def test_renewal_returns_to_the_31st_after_february():
    assert renewal_dates(date(2026, 1, 31), 2) == [date(2026, 2, 28), date(2026, 3, 31)]
