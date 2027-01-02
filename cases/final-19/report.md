# The newer of two cached pages is thrown out

Our cache holds two pages. Both had been read once when a third came in, and page b was thrown out. We expected page a to go, because both were used equally often and a was older. It looks like the code moves a page to the end of its group each time it is read, so the order in which they were stored is lost.

**To reproduce:** `cache = LFUCache(2); cache["a"] = 1; cache["b"] = 2; cache["b"]; cache["a"]; cache["c"] = 3; sorted(cache)`
**Expected:** `["b", "c"]`
**Actual:** `["a", "c"]`
