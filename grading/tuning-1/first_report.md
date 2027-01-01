# Can't book a room right after another meeting

The Oak room was booked from 9 to 10. I tried to book it from 10 to 11 and was told it was taken. I expected the booking to go through, because the first meeting is over by then.

**To reproduce:** `room = Room("Oak"); room.book(9, 10); room.book(10, 11)`
**Expected:** `True`
**Actual:** `False`
