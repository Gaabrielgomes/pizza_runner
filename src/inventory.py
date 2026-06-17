"""
Inventory System
================
Stores consumable and permanent items collected by the player.

Operations:
  add(item_id, quantity)  — add items
  remove(item_id, qty)    — consume items, returns False if not enough
  query(item_id)          — returns current quantity
  has(item_id)            — True if at least one exists
  apply_permanents(stats) — mutate a PlayerStats dict with permanent bonuses
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Optional
from src.items import ITEM_REGISTRY, ItemKind


@dataclass
class Inventory:
    _counts: Dict[str, int] = field(default_factory=dict)

    # ------------------------------------------------------------------
    # Core operations
    # ------------------------------------------------------------------

    def add(self, item_id: str, quantity: int = 1) -> None:
        """Add `quantity` units of `item_id` to the inventory."""
        if item_id not in ITEM_REGISTRY:
            raise ValueError(f"Unknown item: {item_id!r}")
        self._counts[item_id] = self._counts.get(item_id, 0) + quantity

    def remove(self, item_id: str, quantity: int = 1) -> bool:
        """
        Remove `quantity` units of `item_id`.
        Returns True on success, False if not enough stock.
        """
        current = self._counts.get(item_id, 0)
        if current < quantity:
            return False
        self._counts[item_id] = current - quantity
        if self._counts[item_id] == 0:
            del self._counts[item_id]
        return True

    def query(self, item_id: str) -> int:
        """Return how many units of `item_id` are held."""
        return self._counts.get(item_id, 0)

    def has(self, item_id: str) -> bool:
        """Return True if at least one of `item_id` is held."""
        return self._counts.get(item_id, 0) > 0

    def all_items(self) -> Dict[str, int]:
        """Return a copy of the full inventory dict."""
        return dict(self._counts)

    # ------------------------------------------------------------------
    # Stat application
    # ------------------------------------------------------------------

    def apply_permanents(self, stats: Dict) -> Dict:
        """
        Apply all held permanent items to a stats dict.
        Modifies and returns the dict.
        """
        for item_id, count in self._counts.items():
            item = ITEM_REGISTRY[item_id]
            if item.kind == ItemKind.PERMANENT and item.stat_bonus:
                for stat_key, bonus in item.stat_bonus.items():
                    if stat_key in stats:
                        stats[stat_key] += bonus * count
        return stats

    # ------------------------------------------------------------------
    # Representation
    # ------------------------------------------------------------------

    def __repr__(self) -> str:  # pragma: no cover
        parts = ", ".join(f"{k}×{v}" for k, v in self._counts.items())
        return f"Inventory({parts})"
