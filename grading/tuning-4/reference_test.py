from ranking import rank_teams


def test_team_after_a_two_way_tie_for_first_is_third():
    assert rank_teams({"Owls": 42, "Foxes": 42, "Bears": 30})["Bears"] == 3
