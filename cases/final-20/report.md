# Heating stays off in a room that is too cold

I set the thermostat to 20 degrees. The room cooled down to 19.7, but the heating didn't come on. I expected it to start, because the room was colder than the temperature I had asked for. It looks like the code lowers the target a little before it compares it with the room, so small differences don't count.

**To reproduce:** `thermostat = Thermostat(20); thermostat.update(19.7)`
**Expected:** `True`
**Actual:** `False`
