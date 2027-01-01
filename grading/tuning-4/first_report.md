# Wrong rank after a tie for first place

Owls and Foxes tied for first with 42 points, and my team, Bears, came next with 30. We were ranked 2nd. I expected 3rd, because two teams finished ahead of us.

**To reproduce:** `rank_teams({"Owls": 42, "Foxes": 42, "Bears": 30})`
**Expected:** `{"Owls": 1, "Foxes": 1, "Bears": 3}`
**Actual:** `{"Owls": 1, "Foxes": 1, "Bears": 2}`
