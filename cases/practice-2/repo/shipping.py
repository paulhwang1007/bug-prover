"""Shipping costs for the store. All amounts are in cents."""

STANDARD_COST = 599
EXPRESS_COST = 1499
FREE_SHIPPING_MINIMUM = 5000


def shipping_cost(subtotal, discount=0, express=False):
    """Return the shipping cost for an order, in cents.

    Standard shipping costs $5.99.
    Standard shipping is free for orders of $50.00 or more.
    The $50.00 minimum applies to the order total after discounts.
    Express shipping costs $14.99 and is never free.

    Raises ValueError if an amount is negative.
    """
    if subtotal < 0 or discount < 0:
        raise ValueError("amounts cannot be negative")
    if express:
        return EXPRESS_COST
    total = max(subtotal - discount, 0)
    if total >= FREE_SHIPPING_MINIMUM:
        return 0
    return STANDARD_COST
