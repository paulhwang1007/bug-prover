from deepmerge import always_merger


def test_merge_leaves_the_first_dict_unchanged():
    defaults = {"size": 10}
    always_merger.merge(defaults, {"color": "red"})
    assert defaults == {"size": 10}
