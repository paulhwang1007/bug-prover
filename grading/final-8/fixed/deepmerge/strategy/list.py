from __future__ import annotations

import deepmerge.merger
from .core import StrategyList


class ListStrategies(StrategyList):
    """
    Contains the strategies provided for lists.
    """

    NAME = "list"

    @staticmethod
    def strategy_override(
        config: deepmerge.merger.Merger, path: list, base: list, nxt: list
    ) -> list:
        """use the list nxt."""
        return nxt

    @staticmethod
    def strategy_prepend(
        config: deepmerge.merger.Merger, path: list, base: list, nxt: list
    ) -> list:
        """prepend nxt to base."""
        return nxt + base

    @staticmethod
    def strategy_append(config: deepmerge.merger.Merger, path: list, base: list, nxt: list) -> list:
        """append nxt to base."""
        return base + nxt
