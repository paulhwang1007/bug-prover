import pytest

from bookings import Room


def test_empty_room_can_be_booked():
    assert Room("Oak").book(9, 10) is True


def test_overlapping_booking_is_refused():
    room = Room("Oak")
    room.book(9, 12)
    assert room.book(11, 13) is False


def test_separate_bookings_are_allowed():
    room = Room("Oak")
    room.book(9, 10)
    assert room.book(14, 15) is True


def test_end_before_start_is_rejected():
    with pytest.raises(ValueError):
        Room("Oak").book(10, 9)
