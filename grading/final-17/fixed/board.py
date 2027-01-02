"""A task board with columns of cards."""


class Board:
    def __init__(self, names):
        self.columns = {name: [] for name in names}
        self._history = []

    def add_column(self, name):
        """Add an empty column."""
        if name in self.columns:
            raise ValueError(f"column already exists: {name}")
        self._save()
        self.columns[name] = []

    def add(self, card, column):
        """Add a card to the bottom of a column."""
        if column not in self.columns:
            raise KeyError(column)
        self._save()
        self.columns[column].append(card)

    def move(self, card, column):
        """Move a card to the bottom of another column."""
        source = self.find(card)
        if column not in self.columns:
            raise KeyError(column)
        self._save()
        self.columns[source].remove(card)
        self.columns[column].append(card)

    def find(self, card):
        """Return the name of the column that holds a card."""
        for name, cards in self.columns.items():
            if card in cards:
                return name
        raise KeyError(card)

    def undo(self):
        """Undo the last change and return True, or return False if there is none."""
        if not self._history:
            return False
        self.columns = self._history.pop()
        return True

    def _save(self):
        self._history.append({name: list(cards) for name, cards in self.columns.items()})
