"""Reads the member list that the front desk exports as a CSV file."""

import csv
import io


def read_contacts(text):
    """Return the contacts in a CSV file as (name, email) pairs.

    The first line must name the columns. Other columns are ignored.

    Raises ValueError if a column is missing.
    """
    reader = csv.DictReader(io.StringIO(text))
    for column in ("name", "email"):
        if column not in (reader.fieldnames or []):
            raise ValueError(f"missing column: {column}")
    contacts = []
    for row in reader:
        email = (row["email"] or "").strip()
        if email:
            contacts.append((row["name"].strip(), email))
    return contacts
