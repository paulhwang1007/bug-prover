from retry import retry_waits


def test_waits_keep_doubling():
    assert retry_waits(6) == [2, 4, 8, 16, 32, 64]
