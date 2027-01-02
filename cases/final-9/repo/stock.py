"""Stock levels for the shop."""

SHOP_RESERVE = 5


class Stock:
    def __init__(self, counts):
        self.counts = dict(counts)

    def deliver(self, item, amount):
        """Add a delivery and return the new count."""
        self.counts[item] = self.counts.get(item, 0) + amount
        return self.counts[item]

    def reserve(self, item, amount):
        """Reserve items for an online order and return how many are left.

        Raises ValueError if there are not enough.
        """
        if amount <= 0:
            raise ValueError("amount must be positive")
        if amount > self.counts.get(item, 0) - SHOP_RESERVE:
            raise ValueError(f"not enough in stock: {item}")
        self.counts[item] -= amount
        return self.counts[item]
