import pytest

from ledger import tax_collected
from tax import sales_tax


def test_tax_on_a_round_amount():
    assert sales_tax(2000, 5) == 100


def test_tax_is_rounded_to_the_nearest_cent():
    assert sales_tax(1999, 5) == 100
    assert sales_tax(1003, 5) == 50


def test_total_tax_for_the_day():
    assert tax_collected([2000, 1000], 5) == 150


def test_negative_amount_is_rejected():
    with pytest.raises(ValueError):
        sales_tax(-1, 5)
