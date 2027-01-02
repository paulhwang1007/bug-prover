# Staff can open a denied folder

Our rules let staff open `/reports` but deny them `/reports/salaries`. Staff can still open the salaries folder. I expected the deny rule to stop them, because both rules match that path and one of them says no. It looks like the check stops at the first rule that matches, so the later deny rule is never read.

**To reproduce:** `can_open("staff", "/reports/salaries", [("allow", "staff", "/reports"), ("deny", "staff", "/reports/salaries")])`
**Expected:** `False`
**Actual:** `True`
