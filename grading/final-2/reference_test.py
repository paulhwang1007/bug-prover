from race_stats import median_time


def test_median_of_four_times_is_halfway_between_the_middle_two():
    assert median_time([1200, 1260, 1380, 1500]) == 1320
