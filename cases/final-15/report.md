# Overnight parking is charged as one hour

A car entered on Monday at 10:00 and left on Tuesday at 11:00, and the fee came out as $2.00. The README says parking costs "$2.00 for every hour that has started", so 25 hours should cost $50.00. It looks like the code only uses the part of the stay that is left over after whole days.

**To reproduce:** `parking_fee(datetime(2026, 3, 2, 10), datetime(2026, 3, 3, 11))`
**Expected:** `5000`
**Actual:** `200`
