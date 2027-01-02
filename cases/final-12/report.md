# Default settings change after a merge

Our default settings are in one dict, and each user's settings are merged into it. After the first user, the defaults had that user's color in them. I expected `merge` to leave both of its arguments alone, because it returns the merged result. It looks like the code writes the new keys straight into the first dict.

**To reproduce:** `defaults = {"size": 10}; always_merger.merge(defaults, {"color": "red"}); defaults`
**Expected:** `{"size": 10}`
**Actual:** `{"size": 10, "color": "red"}`
