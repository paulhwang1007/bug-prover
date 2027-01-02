from access import can_open


def test_deny_rule_listed_after_an_allow_rule_still_applies():
    rules = [("allow", "staff", "/reports"), ("deny", "staff", "/reports/salaries")]
    assert can_open("staff", "/reports/salaries", rules) is False
