import pytest

from front_page import front_page
from teaser import teaser


def test_short_text_is_not_changed():
    assert teaser("Our team won", 20) == "Our team won"


def test_long_text_ends_in_dots():
    # The editors don't want half words on the front page, so a teaser
    # always ends after a whole word, even if more letters would fit.
    assert teaser("Our team won the cup", 11) == "Our team…"


def test_line_breaks_become_spaces():
    assert teaser("Our team\nwon", 20) == "Our team won"


def test_width_must_be_positive():
    with pytest.raises(ValueError):
        teaser("Our team won", 0)


def test_front_page():
    assert front_page([("Sports", "Our team won")]) == ["Sports: Our team won"]
