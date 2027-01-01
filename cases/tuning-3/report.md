# Sales tax is one cent too low

I sold an item for $0.50 with 5% tax and the tax came out as 2 cents. The exact tax is 2.5 cents. The docstring of `sales_tax` says the tax is "rounded to the nearest cent", so this should be 3 cents. It looks like the code uses Python's `round`, which turns 2.5 into 2 instead of rounding half a cent up.

**To reproduce:** `sales_tax(50, 5)`
**Expected:** `3`
**Actual:** `2`
