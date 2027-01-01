import pytest

from shipping import shipping_cost


def test_small_order_pays_standard_shipping():
    assert shipping_cost(2000) == 599


def test_large_order_ships_free():
    assert shipping_cost(8000) == 0


def test_express_is_never_free():
    assert shipping_cost(8000, express=True) == 1499


def test_negative_amount_is_rejected():
    with pytest.raises(ValueError):
        shipping_cost(-1)
