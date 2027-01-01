# Renewal day changes after February

My subscription started on January 31. It renewed on February 28, which is fine, but the next renewal was on March 28. I expected March 31, because I signed up on the last day of the month and March has 31 days.

**To reproduce:** `renewal_dates(date(2026, 1, 31), 2)`
**Expected:** `[date(2026, 2, 28), date(2026, 3, 31)]`
**Actual:** `[date(2026, 2, 28), date(2026, 3, 28)]`
