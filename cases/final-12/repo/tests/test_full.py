import pytest

from deepmerge import conservative_merger, always_merger, merge_or_raise
from deepmerge.exception import InvalidMerge


def test_merge_or_raise_raises_exception():
    base = {"foo": 0, "baz": 2}
    nxt = {"bar": 1, "foo": "a string!"}
    with pytest.raises(InvalidMerge) as exc_info:
        merge_or_raise.merge(base, nxt)
    exc = exc_info.value
    assert exc.strategy_list_name == "type conflict"
    assert exc.config == merge_or_raise
    assert exc.path == ["foo"]
    assert exc.base == 0
    assert exc.nxt == "a string!"


@pytest.mark.parametrize("base, nxt, expected", [("dooby", "fooby", "dooby"), (-10, "goo", -10)])
def test_use_existing(base, nxt, expected):
    assert conservative_merger.merge(base, nxt) == expected


def test_lists_are_joined():
    assert always_merger.merge({"baz": ["a"]}, {"baz": ["b"]}) == {"baz": ["a", "b"]}
