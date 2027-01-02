# Changing a setting to 0 has no effect

Our base settings have `"retries": "auto"` and a user changed it to `0`, but the merged settings still say `"auto"`. We use the strategy `override_if_not_empty`. Its docstring says the new object is used unless it is "empty or null", and the number 0 is neither. It looks like the code tests whether the new value counts as true.

**To reproduce:** `Merger([(dict, "merge")], ["override"], ["override_if_not_empty"]).merge({"retries": "auto"}, {"retries": 0})`
**Expected:** `{"retries": 0}`
**Actual:** `{"retries": "auto"}`
