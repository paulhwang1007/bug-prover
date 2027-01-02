from io import StringIO

from dotenv import dotenv_values


def test_comment_after_an_empty_value_is_ignored():
    assert dotenv_values(stream=StringIO("TOKEN= # ask Kim")) == {"TOKEN": ""}
