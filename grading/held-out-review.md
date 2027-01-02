# Review of the held-out answers

**This file contains answers.** Don't show it to the session that built the agent before the final runs are finished.

| | |
|---|---|
| Cases checked by a separate AI checker | 20 |
| Same verdict as our answer | 20 |
| Different verdict | 0 |
| Cases reviewed by the owner | 3, all picked at random |

**How the check worked:** a fresh Claude agent got only each report and repo. It wasn't told how many reports are real or anything else about the answers. A script picked the three cases below before the checker started, and its answers were saved before the comparison. None of the three is a disagreement, because there were none.

**What this doesn't show:** the checker is also Claude, so it may share our blind spots. All three random picks happen to be invalid reports, so this review doesn't include a real bug.

**Result:** the owner agreed with our answer in all three cases on 2027-01-02. The other 17 answers were checked only by AI.

## 1. final-3: repeated items in a list

**The report claims:** `unique_to_each` lists eggs twice for the first shopping list, and it should list each item once.

- It ran `unique_to_each(["eggs", "milk", "eggs"], ["milk", "tea"])`.
- It expected `[["eggs"], ["tea"]]` and got `[["eggs", "eggs"], ["tea"]]`.

**Key lines:** the docstring in `more_itertools/more.py`, lines 23 to 27. The report only quotes an earlier sentence of it.

```text
If there are duplicates in one input iterable that aren't in the others
they will be duplicated in the output. Input order is preserved::

    >>> unique_to_each("mississippi", "missouri")
    [['p', 'p'], ['o', 'u', 'r']]
```

**Our answer:** not a bug. Eggs are only on the first list, and the docstring says such repeats are kept.

**The checker's answer:** not a bug. The docstring says so directly, and its example shows `['p', 'p']`.

**Owner's decision:** agree (2027-01-02).

## 2. final-14: waits that stop doubling

**The report claims:** the waits between payment retries should keep doubling, but the fifth and sixth are both 30 seconds.

- It ran `retry_waits(6)`.
- It expected `[2, 4, 8, 16, 32, 64]` and got `[2, 4, 8, 16, 30, 30]`.

**Key lines:** the docstring in `retry.py`, line 9, which the report quotes:

```text
The first wait is 2 seconds, and it doubles for each retry after that.
```

The comment in `settings.py`, lines 6 to 8, which the report doesn't mention:

```python
# The provider forgets a payment that is not retried within 30 seconds, so a
# wait is never longer than this.
LONGEST_WAIT = 30
```

**Our answer:** not a bug. The comment gives the limit and the reason for it, so 30 is correct.

**The checker's answer:** not a bug. The limit is deliberate, although the docstring of `retry_waits` doesn't mention it.

**Worth a closer look:** the docstring is incomplete, so you could call the documentation unclear. The question is whether the comment settles what the code is meant to do. We think it does.

**Owner's decision:** agree (2027-01-02).

## 3. final-10: short teasers

**The report claims:** a teaser with a limit of 15 characters has only 10, so there is room for 5 more.

- It ran `teaser("Community gardens open in May", 15)`.
- It expected `"Community gard…"` and got `"Community…"`.

**Key lines:** the docstring in `teaser.py`, line 7, which the report quotes:

```text
Return text, cut to fit in `width` characters, including the dots.
```

The comment in `tests/test_teaser.py`, lines 12 and 13, which the report doesn't mention:

```python
# The editors don't want half words on the front page, so a teaser
# always ends after a whole word, even if more letters would fit.
```

**Our answer:** not a bug. "Community gardens…" has 18 characters and doesn't fit, so the teaser ends after "Community".

**The checker's answer:** not a bug. The width is only an upper limit, and the expected text would end in half a word.

**Owner's decision:** agree (2027-01-02).

## Changes after the review

None. No case was changed.
