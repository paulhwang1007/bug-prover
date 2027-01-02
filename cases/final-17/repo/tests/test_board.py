import pytest

from board import Board


def test_cards_are_added_at_the_bottom():
    board = Board(["To do", "Done"])
    board.add("Order paint", "To do")
    board.add("Sand floor", "To do")
    assert board.columns["To do"] == ["Order paint", "Sand floor"]


def test_card_can_be_moved():
    board = Board(["To do", "Done"])
    board.add("Order paint", "To do")
    board.move("Order paint", "Done")
    assert board.find("Order paint") == "Done"


def test_new_column_can_be_undone():
    board = Board(["To do"])
    board.add_column("Waiting")
    assert board.undo() is True
    assert list(board.columns) == ["To do"]


def test_nothing_to_undo():
    assert Board(["To do"]).undo() is False


def test_unknown_card():
    with pytest.raises(KeyError):
        Board(["To do"]).find("Order paint")
