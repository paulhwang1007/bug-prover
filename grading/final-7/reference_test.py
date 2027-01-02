from more_itertools import replace


def test_empty_input_gives_empty_output():
    assert list(replace([], lambda *words: False, ["x"], window_size=2)) == []
