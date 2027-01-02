# Undo leaves a moved card in its new column

I moved the card "Order paint" from To do to Done by mistake and called `undo`, but the card stayed in Done. The README says undo "puts every card back where it was before the last change", so it should be in To do again. It looks like the saved copy of the board still shares its lists of cards with the live one.

**To reproduce:** `board = Board(["To do", "Done"]); board.add("Order paint", "To do"); board.move("Order paint", "Done"); board.undo(); board.columns`
**Expected:** `{"To do": ["Order paint"], "Done": []}`
**Actual:** `{"To do": [], "Done": ["Order paint"]}`
