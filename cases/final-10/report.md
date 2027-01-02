# Teasers come out much shorter than the limit

I asked for a teaser of 15 characters for our article about the community garden, and I got only 10. The docstring of `teaser` says the text is cut to fit "in `width` characters, including the dots", so there is room for 5 more. It looks like the code goes back to the last space after it has already cut the text to the right length.

**To reproduce:** `teaser("Community gardens open in May", 15)`
**Expected:** `"Community gard…"`
**Actual:** `"Community…"`
