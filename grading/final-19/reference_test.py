from cachetools import LFUCache


def test_item_stored_first_is_discarded_on_a_tie():
    cache = LFUCache(2)
    cache["a"] = 1
    cache["b"] = 2
    cache["b"]
    cache["a"]
    cache["c"] = 3
    assert sorted(cache) == ["b", "c"]
