from board import Board


def test_undo_puts_a_moved_card_back():
    board = Board(["To do", "Done"])
    board.add("Order paint", "To do")
    board.move("Order paint", "Done")
    board.undo()
    assert board.columns == {"To do": ["Order paint"], "Done": []}
