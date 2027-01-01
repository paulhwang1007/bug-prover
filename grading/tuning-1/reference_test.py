from bookings import Room


def test_room_can_be_booked_from_the_hour_another_booking_ends():
    room = Room("Oak")
    room.book(9, 10)
    assert room.book(10, 11) is True
