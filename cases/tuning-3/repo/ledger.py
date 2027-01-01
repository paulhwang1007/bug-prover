"""Daily totals for the accounting team."""

from tax import sales_tax


def tax_collected(sales, percent):
    """Return the total tax on a list of sales, in cents.

    Tax is rounded on each sale. A tax that ends in exactly half a cent goes to
    the nearest even cent, so that the halves don't always add up in our favor.
    """
    return sum(sales_tax(amount, percent) for amount in sales)
