# Waiting times stop doubling after the fourth retry

I looked at the waits for six retries of a failed payment, and the last two were both 30 seconds. The docstring of `retry_waits` says "The first wait is 2 seconds, and it doubles for each retry after that", so they should be 32 and 64 seconds. It looks like the code replaces every longer wait with the same fixed number.

**To reproduce:** `retry_waits(6)`
**Expected:** `[2, 4, 8, 16, 32, 64]`
**Actual:** `[2, 4, 8, 16, 30, 30]`
