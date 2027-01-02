import pytest

from stock import Stock


def test_reserved_items_are_taken_off_the_count():
    assert Stock({"lamp": 40}).reserve("lamp", 3) == 37


def test_delivery_is_added_to_the_count():
    assert Stock({"lamp": 4}).deliver("lamp", 20) == 24


def test_order_larger_than_the_count_is_refused():
    with pytest.raises(ValueError):
        Stock({"lamp": 12}).reserve("lamp", 30)


def test_unknown_item_is_refused():
    with pytest.raises(ValueError):
        Stock({}).reserve("lamp", 1)
