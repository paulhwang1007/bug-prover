from access import can_open, covers
from folders import visible_folders


def test_allowed_folder_can_be_opened():
    assert can_open("staff", "/reports/2026", [("allow", "staff", "/reports")]) is True


def test_denied_folder_cannot_be_opened():
    assert can_open("staff", "/reports", [("deny", "staff", "/reports")]) is False


def test_rules_for_other_groups_are_ignored():
    assert can_open("guests", "/reports", [("allow", "staff", "/reports")]) is False


def test_folder_with_a_longer_name_is_not_covered():
    assert covers("/reports", "/reports-old") is False


def test_visible_folders():
    rules = [("allow", "staff", "/reports"), ("allow", "staff", "/photos")]
    assert visible_folders("staff", ["/reports", "/plans", "/photos"], rules) == ["/photos", "/reports"]
