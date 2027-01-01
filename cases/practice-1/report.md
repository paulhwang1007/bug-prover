# Charged for shipping on a $50 order

My order came to exactly $50.00 and I was charged $5.99 for standard shipping. The docstring of `shipping_cost` says "Standard shipping is free for orders of $50.00 or more", so this order should ship free. It looks like the comparison with the minimum leaves out the minimum itself.

**To reproduce:** `shipping_cost(5000)`
**Expected:** `0`
**Actual:** `599`
