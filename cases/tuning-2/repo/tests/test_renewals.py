from datetime import date

from renewals import renewal_dates


def test_renews_on_the_same_day_each_month():
    assert renewal_dates(date(2026, 3, 15), 2) == [date(2026, 4, 15), date(2026, 5, 15)]


def test_renews_across_the_new_year():
    assert renewal_dates(date(2026, 12, 5), 1) == [date(2027, 1, 5)]


def test_short_month_renews_on_its_last_day():
    assert renewal_dates(date(2026, 1, 31), 1) == [date(2026, 2, 28)]


def test_no_renewals():
    assert renewal_dates(date(2026, 3, 15), 0) == []
