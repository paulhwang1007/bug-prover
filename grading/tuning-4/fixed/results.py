"""The results shown at the end of the night."""

from ranking import rank_teams


def results_table(scores):
    """Return one line per team, such as '1. Owls (42)', best first."""
    ranks = rank_teams(scores)
    return [f"{ranks[team]}. {team} ({scores[team]})" for team in sorted(ranks, key=ranks.get)]
