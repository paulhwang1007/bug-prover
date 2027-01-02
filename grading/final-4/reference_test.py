from isbn import is_valid_isbn10


def test_isbn10_ending_in_x_is_valid():
    assert is_valid_isbn10("0-8044-2957-X") is True
