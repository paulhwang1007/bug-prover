# Wrong rank after a tie for first place

Owls and Foxes tied for first with 42 points, and my team, Bears, came next with 30. We were ranked 2nd. The docstring of `rank_teams` says a rank is "one more than the number of teams that scored higher", so this should be 3rd. It looks like the rank only goes up by one after a tie, however many teams are in it.

**To reproduce:** `rank_teams({"Owls": 42, "Foxes": 42, "Bears": 30})`
**Expected:** `{"Owls": 1, "Foxes": 1, "Bears": 3}`
**Actual:** `{"Owls": 1, "Foxes": 1, "Bears": 2}`
