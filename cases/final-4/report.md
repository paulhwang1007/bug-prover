# Checking the ISBN of a paperback crashes

I typed in the number from the back of a paperback, 0-8044-2957-X, and the check crashed. I expected it to be accepted, because I copied the number exactly as it is printed on the cover. It looks like the code turns every character into a whole number, and it can't do that with the last one.

**To reproduce:** `is_valid_isbn10("0-8044-2957-X")`
**Expected:** `True`
**Actual:** `ValueError: invalid literal for int() with base 10: 'X'`
