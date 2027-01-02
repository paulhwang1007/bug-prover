"""Checks for the book numbers typed in at the front desk."""


def clean(code):
    """Return a book number without spaces and hyphens."""
    return code.replace("-", "").replace(" ", "")


def is_valid_isbn10(code):
    """Return True if code is a valid ISBN-10."""
    code = clean(code)
    if len(code) != 10:
        return False
    check = 10 if code[9] == "X" else int(code[9])
    total = check + sum((10 - i) * int(character) for i, character in enumerate(code[:9]))
    return total % 11 == 0


def is_valid_isbn13(code):
    """Return True if code is a valid ISBN-13."""
    code = clean(code)
    if len(code) != 13:
        return False
    total = sum(int(character) * (3 if i % 2 else 1) for i, character in enumerate(code))
    return total % 10 == 0
