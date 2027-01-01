# Charged for shipping on a $52 order

I ordered $52.00 of items with a $5.00 coupon and was charged $5.99 for standard shipping. I expected free shipping, because the store offers it on $50 orders.

**To reproduce:** `shipping_cost(5200, discount=500)`
**Expected:** `0`
**Actual:** `599`
