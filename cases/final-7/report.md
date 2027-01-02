# An empty list comes back with a None in it

I use `replace` to swap pairs of words in a text. For an empty text, the result was a list with `None` in it, and the next step failed on that. I expected an empty list, because there is nothing to replace and nothing to keep. It looks like the code fills up the last window with `None` and then treats it as an item.

**To reproduce:** `list(replace([], lambda *words: False, ["x"], window_size=2))`
**Expected:** `[]`
**Actual:** `[None]`
