from ranking import rank_teams
from results import results_table


def test_highest_score_is_first():
    assert rank_teams({"Owls": 30, "Foxes": 42}) == {"Foxes": 1, "Owls": 2}


def test_equal_scores_share_a_rank():
    assert rank_teams({"Owls": 42, "Foxes": 42}) == {"Owls": 1, "Foxes": 1}


def test_results_are_listed_best_first():
    assert results_table({"Owls": 30, "Foxes": 42}) == ["1. Foxes (42)", "2. Owls (30)"]


def test_no_teams():
    assert rank_teams({}) == {}
