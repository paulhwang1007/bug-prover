import pytest

from boltons.timeutils import parse_timedelta


def test_text_without_a_number_is_refused():
    with pytest.raises(ValueError):
        parse_timedelta("ten minutes")
