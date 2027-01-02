import pytest

from retry import retry_waits


def test_waits_get_longer():
    assert retry_waits(3) == [2, 4, 8]


def test_no_retries():
    assert retry_waits(0) == []


def test_too_many_retries():
    with pytest.raises(ValueError):
        retry_waits(9)
