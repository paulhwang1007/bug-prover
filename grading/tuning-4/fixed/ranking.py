"""Rankings for a quiz night."""


def rank_teams(scores):
    """Return the rank of each team, where the highest score is rank 1.

    `scores` maps team names to points. Teams with equal points share a rank.
    A team's rank is one more than the number of teams that scored higher.
    """
    ranks = {}
    rank = 0
    previous = None
    for position, team in enumerate(sorted(scores, key=scores.get, reverse=True), 1):
        if scores[team] != previous:
            rank = position
            previous = scores[team]
        ranks[team] = rank
    return ranks
