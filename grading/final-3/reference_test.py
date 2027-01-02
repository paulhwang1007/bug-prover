from more_itertools import unique_to_each


def test_repeated_item_is_listed_once():
    lists = unique_to_each(["eggs", "milk", "eggs"], ["milk", "tea"])
    assert lists == [["eggs"], ["tea"]]
