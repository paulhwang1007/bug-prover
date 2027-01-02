import pytest

from cachetools import LFUCache, LRUCache


def test_lfu_discards_the_item_used_least():
    cache = LFUCache(maxsize=2)
    cache[1] = 1
    cache[1]
    cache[2] = 2
    cache[3] = 3
    assert sorted(cache) == [1, 3]


def test_lfu_popitem_on_an_empty_cache():
    with pytest.raises(KeyError):
        LFUCache(maxsize=2).popitem()


def test_lru_discards_the_item_not_used_for_longest():
    cache = LRUCache(maxsize=2)
    cache[1] = 1
    cache[2] = 2
    cache[1]
    cache[3] = 3
    assert sorted(cache) == [1, 3]


def test_sizes_are_added_up():
    cache = LRUCache(maxsize=10, getsizeof=len)
    cache["a"] = "12345"
    cache["b"] = "123"
    assert cache.currsize == 8


def test_value_that_is_too_large_is_refused():
    with pytest.raises(ValueError):
        LRUCache(maxsize=2, getsizeof=len)["a"] = "123"
