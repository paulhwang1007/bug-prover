"""Short texts for the front page of the village news."""

DOTS = "…"


def teaser(text, width):
    """Return text, cut to fit in `width` characters, including the dots.

    Text that already fits is returned as it is.
    """
    if width < 1:
        raise ValueError("width must be at least 1")
    text = " ".join(text.split())
    if len(text) <= width:
        return text
    kept = text[: width - 1]
    if text[width - 1] != " ":
        kept = kept.rpartition(" ")[0]
    return kept.rstrip() + DOTS
