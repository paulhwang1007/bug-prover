# Can't book a room right after another meeting

The Oak room was booked from 9 to 10. I tried to book it from 10 to 11 and was told it was taken. The README says a booking runs "up to, but not including, its end hour", so the room should be free at 10. It looks like the overlap check counts the end hour as taken.

**To reproduce:** `room = Room("Oak"); room.book(9, 10); room.book(10, 11)`
**Expected:** `True`
**Actual:** `False`
