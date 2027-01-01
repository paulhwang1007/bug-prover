# Sales tax is one cent too low

I sold an item for $0.50 with 5% tax and the tax came out as 2 cents. The exact tax is 2.5 cents. I expected 3 cents, because tax is rounded to the nearest cent and half a cent rounds up.

**To reproduce:** `sales_tax(50, 5)`
**Expected:** `3`
**Actual:** `2`
