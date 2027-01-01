from shipping import shipping_cost


def test_52_dollar_order_with_coupon_ships_free():
    assert shipping_cost(5200, discount=500) == 0
