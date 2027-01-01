# Renewal day changes after February

My subscription started on January 31. It renewed on February 28, which is fine, but the next renewal was on March 28. The README says a subscription renews "on the same day of the month", so this should be March 31. It looks like each date is worked out from the one before, so the original day is lost after a short month.

**To reproduce:** `renewal_dates(date(2026, 1, 31), 2)`
**Expected:** `[date(2026, 2, 28), date(2026, 3, 31)]`
**Actual:** `[date(2026, 2, 28), date(2026, 3, 28)]`
