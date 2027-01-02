from isbn import is_valid_isbn10, is_valid_isbn13


def test_valid_isbn10():
    assert is_valid_isbn10("0-306-40615-2") is True


def test_isbn10_with_a_typing_mistake():
    assert is_valid_isbn10("0-306-40651-2") is False


def test_isbn10_with_a_missing_digit():
    assert is_valid_isbn10("0-306-4061-2") is False


def test_valid_isbn13():
    assert is_valid_isbn13("978-0-306-40615-7") is True


def test_isbn13_with_a_typing_mistake():
    assert is_valid_isbn13("978-0-306-40615-1") is False
