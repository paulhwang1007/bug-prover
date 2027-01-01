# Charged for shipping on a $52 order

I ordered $52.00 of items with a $5.00 coupon and was charged $5.99 for standard shipping. The docstring of `shipping_cost` says "Standard shipping is free for orders of $50.00 or more", so this order should ship free. It looks like the coupon is taken off before the comparison with the minimum.

**To reproduce:** `shipping_cost(5200, discount=500)`
**Expected:** `0`
**Actual:** `599`
