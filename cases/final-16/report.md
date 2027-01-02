# A waiting time written in words becomes zero

I wrote the pause between two backups as "ten minutes" instead of "10 minutes", and the second backup started right away. No error was shown. The docstring of `parse_timedelta` lists "ValueError: on parse failure", so this text should be refused. It looks like the code adds up the parts it recognizes and doesn't notice when there are none.

**To reproduce:** `parse_timedelta("ten minutes")`
**Expected:** `ValueError`
**Actual:** `timedelta(0)`
