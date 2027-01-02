# Repeated entries in the list of unique items

We compared two shopping lists to see what is only on one of them. Eggs were on the first list twice, and the result has them twice as well. The docstring of `unique_to_each` says it returns the elements "that aren't in the other input iterables", so each should be listed once. It looks like the code filters the full list and never removes repeats.

**To reproduce:** `unique_to_each(["eggs", "milk", "eggs"], ["milk", "tea"])`
**Expected:** `[["eggs"], ["tea"]]`
**Actual:** `[["eggs", "eggs"], ["tea"]]`
