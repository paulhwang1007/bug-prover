"""Builds the list of articles on the front page."""

from teaser import teaser


def front_page(articles, width=60):
    """Return one line per article, such as 'Sports: Our team won the cup'."""
    return [f"{section}: {teaser(text, width)}" for section, text in articles]
