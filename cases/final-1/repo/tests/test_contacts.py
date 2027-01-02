import pytest

from contacts import read_contacts
from newsletter import recipients


def test_contacts_are_read_in_order():
    text = "name,email\nAda,ada@example.org\nBen,ben@example.org\n"
    assert read_contacts(text) == [("Ada", "ada@example.org"), ("Ben", "ben@example.org")]


def test_other_columns_are_ignored():
    text = "id,name,email\n7,Ada,ada@example.org\n"
    assert read_contacts(text) == [("Ada", "ada@example.org")]


def test_file_without_an_email_column_is_refused():
    with pytest.raises(ValueError):
        read_contacts("name,phone\nAda,555-0100\n")


def test_recipients():
    assert recipients("name,email\nAda,ada@example.org\n") == ["Ada <ada@example.org>"]
