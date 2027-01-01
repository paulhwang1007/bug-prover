"""Meeting room bookings."""


class Room:
    def __init__(self, name):
        self.name = name
        self.bookings = []

    def is_free(self, start, end):
        """Return True if no booking overlaps the time from start to end."""
        for booked_start, booked_end in self.bookings:
            if start <= booked_end and end > booked_start:
                return False
        return True

    def book(self, start, end):
        """Book the room and return True, or return False if it is taken.

        Raises ValueError if the times are not valid.
        """
        if not 0 <= start < end <= 24:
            raise ValueError("start must be before end, and both from 0 to 24")
        if not self.is_free(start, end):
            return False
        self.bookings.append((start, end))
        return True
