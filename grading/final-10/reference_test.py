from teaser import teaser


def test_teaser_fills_the_whole_width():
    assert teaser("Community gardens open in May", 15) == "Community gard…"
