import pytest

from contacts import read_contacts


def test_row_with_a_blank_email_is_refused():
    with pytest.raises(ValueError):
        read_contacts("name,email\nAda,ada@example.org\nBen,\n")
