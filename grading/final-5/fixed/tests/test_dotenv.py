import io
import os
from unittest import mock

import pytest

import dotenv


@pytest.mark.parametrize(
    "env,string,interpolate,expected",
    [
        # Defined in environment, with and without interpolation
        ({"b": "c"}, "a=$b", False, {"a": "$b"}),
        ({"b": "c"}, "a=$b", True, {"a": "$b"}),
        ({"b": "c"}, "a=${b}", False, {"a": "${b}"}),
        ({"b": "c"}, "a=${b}", True, {"a": "c"}),
        ({"b": "c"}, "a=${b:-d}", False, {"a": "${b:-d}"}),
        ({"b": "c"}, "a=${b:-d}", True, {"a": "c"}),
        # Defined in file
        ({}, "b=c\na=${b}", True, {"a": "c", "b": "c"}),
        # Undefined
        ({}, "a=${b}", True, {"a": ""}),
        ({}, "a=${b:-d}", True, {"a": "d"}),
        # With quotes
        ({"b": "c"}, 'a="${b}"', True, {"a": "c"}),
        ({"b": "c"}, "a='${b}'", True, {"a": "c"}),
        # With surrounding text
        ({"b": "c"}, "a=x${b}y", True, {"a": "xcy"}),
        # Self-referential
        ({"a": "b"}, "a=${a}", True, {"a": "b"}),
        ({}, "a=${a}", True, {"a": ""}),
        ({"a": "b"}, "a=${a:-c}", True, {"a": "b"}),
        ({}, "a=${a:-c}", True, {"a": "c"}),
        # Reused
        ({"b": "c"}, "a=${b}${b}", True, {"a": "cc"}),
        # Re-defined and used in file
        ({"b": "c"}, "b=d\na=${b}", True, {"a": "d", "b": "d"}),
        ({}, "a=b\na=c\nd=${a}", True, {"a": "c", "d": "c"}),
        ({}, "a=b\nc=${a}\nd=e\nc=${d}", True, {"a": "b", "c": "e", "d": "e"}),
    ],
)
def test_dotenv_values_string_io(env, string, interpolate, expected):
    with mock.patch.dict(os.environ, env, clear=True):
        stream = io.StringIO(string)
        stream.seek(0)

        result = dotenv.dotenv_values(stream=stream, interpolate=interpolate)

        assert result == expected


@pytest.mark.parametrize(
    "string,expected",
    [
        ("", {}),
        ("a=b", {"a": "b"}),
        ("a = b ", {"a": "b"}),
        ("export a=b", {"a": "b"}),
        ("a=b # c", {"a": "b"}),
        ("a=b#c", {"a": "b#c"}),
        ("a='b # c'", {"a": "b # c"}),
        ("# a=b", {}),
        ("a=", {"a": ""}),
        ("a", {"a": None}),
    ],
)
def test_file_format(string, expected):
    assert dotenv.dotenv_values(stream=io.StringIO(string)) == expected


def test_load_dotenv_keeps_existing_variables():
    with mock.patch.dict(os.environ, {"a": "b"}, clear=True):
        dotenv.load_dotenv(stream=io.StringIO("a=c\nd=e"))
        assert os.environ["a"] == "b"
        assert os.environ["d"] == "e"
