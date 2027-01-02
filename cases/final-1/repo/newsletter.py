"""Prepares the monthly newsletter."""

from contacts import read_contacts


def recipients(text):
    """Return the 'To' line for each member who gets the newsletter by email.

    Members who gave no email address get a printed copy instead, so
    `read_contacts` leaves them out.
    """
    return [f"{name} <{email}>" for name, email in read_contacts(text)]
