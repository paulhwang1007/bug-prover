from race_stats import clock, fastest_time, mean_time, median_time


def test_fastest_time():
    assert fastest_time([1380, 1200, 1265]) == 1200


def test_mean_time():
    assert mean_time([1200, 1300]) == 1250


def test_median_time():
    assert median_time([1380, 1200, 1265]) == 1265


def test_clock():
    assert clock(1265) == "21:05"
