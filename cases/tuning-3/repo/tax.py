"""Sales tax. All amounts are in whole cents."""


def sales_tax(amount, percent):
    """Return the tax on an amount, rounded to the nearest cent.

    `percent` is a whole number, such as 5 for 5%.

    Raises ValueError if either number is negative.
    """
    if amount < 0 or percent < 0:
        raise ValueError("amount and percent cannot be negative")
    return round(amount * percent / 100)
