from shipping import shipping_cost


def test_order_of_exactly_50_dollars_ships_free():
    assert shipping_cost(5000) == 0
