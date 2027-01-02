# Median time is too high with four runners

Four people finished our Sunday race in 1200, 1260, 1380 and 1500 seconds, and the median was shown as 1380. I worked it out by hand and expected 1320, because two runners were faster than that and two were slower. It looks like the code always picks one runner from the sorted list, even when there are two in the middle.

**To reproduce:** `median_time([1200, 1260, 1380, 1500])`
**Expected:** `1320`
**Actual:** `1380`
