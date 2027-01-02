"""Decides when to try a failed payment again."""

from settings import LONGEST_WAIT, MAX_RETRIES


def retry_waits(retries):
    """Return the wait before each retry, in seconds.

    The first wait is 2 seconds, and it doubles for each retry after that.

    Raises ValueError if there are too many retries.
    """
    if not 0 <= retries <= MAX_RETRIES:
        raise ValueError(f"retries must be from 0 to {MAX_RETRIES}")
    return [min(2**n, LONGEST_WAIT) for n in range(1, retries + 1)]
