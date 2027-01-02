from stock import Stock


def test_ten_of_twelve_lamps_can_be_reserved():
    assert Stock({"lamp": 12}).reserve("lamp", 10) == 2
