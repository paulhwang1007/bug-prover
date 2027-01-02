"""Statistics for the running club's race results. Times are in seconds."""


def fastest_time(times):
    """Return the winning time."""
    return min(times)


def mean_time(times):
    """Return the mean of a list of times."""
    return sum(times) / len(times)


def median_time(times):
    """Return the median of a list of times."""
    ordered = sorted(times)
    middle = len(ordered) // 2
    if len(ordered) % 2 == 0:
        return (ordered[middle - 1] + ordered[middle]) / 2
    return ordered[middle]


def clock(seconds):
    """Format a time as minutes and seconds, such as '21:05'."""
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"
