# Online order is refused while there is enough stock

There were 12 lamps on the shelf and a customer tried to order 10 of them online. The order failed with a message that there aren't enough. I expected it to go through, because 10 is less than 12 and nobody else had reserved any. It looks like the code takes some items off the count before it compares it with the order.

**To reproduce:** `stock = Stock({"lamp": 12}); stock.reserve("lamp", 10)`
**Expected:** `2`
**Actual:** `ValueError: not enough in stock: lamp`
