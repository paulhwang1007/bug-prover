"""The receipt printed at the exit."""

from parking import parking_fee


def receipt(plate, entered, left):
    """Return the text of a receipt, such as 'AB-123: $4.00'."""
    return f"{plate}: ${parking_fee(entered, left) / 100:.2f}"
