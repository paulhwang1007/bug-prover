import humanize


def test_value_that_rounds_up_to_ten_keeps_three_digits():
    assert humanize.metric(9999, "W") == "10.0 kW"
