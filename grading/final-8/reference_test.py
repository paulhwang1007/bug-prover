from deepmerge import Merger


def test_zero_overrides_a_value_of_another_type():
    merger = Merger([(dict, "merge")], ["override"], ["override_if_not_empty"])
    assert merger.merge({"retries": "auto"}, {"retries": 0}) == {"retries": 0}
