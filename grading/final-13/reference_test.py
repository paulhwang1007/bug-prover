import os
from io import StringIO
from unittest import mock

from dotenv import dotenv_values


def test_environment_is_used_inside_a_value():
    with mock.patch.dict(os.environ, {"HOST": "example.org"}):
        values = dotenv_values(stream=StringIO("HOST=localhost\nURL=http://${HOST}"))
    assert values["URL"] == "http://example.org"
