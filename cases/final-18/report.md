# Too many digits for a value just under 10 kilowatts

Our power meter shows three digits everywhere, but a reading of 9999 watts came out as "10.00 kW", which has four. The docstring of `metric` says `precision` is the "number of digits the output should contain", and the default is 3, so this should be "10.0 kW". It looks like the decimals are counted before the value is rounded up.

**To reproduce:** `humanize.metric(9999, "W")`
**Expected:** `"10.0 kW"`
**Actual:** `"10.00 kW"`
