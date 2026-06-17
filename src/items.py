from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Dict, Optional


class ItemKind(Enum):
    CONSUMABLE = auto()
    PERMANENT  = auto()


@dataclass(frozen=True)
class ItemDef:
    id: str
    name: str
    kind: ItemKind
    description: str
    color: tuple                        
    stat_bonus: Optional[Dict] = None  
    effect_duration: float = 0.0        
    icon_char: str = "?"              

ITEM_REGISTRY: Dict[str, ItemDef] = {}


def _reg(item: ItemDef) -> ItemDef:
    ITEM_REGISTRY[item.id] = item
    return item


ENERGY_DRINK = _reg(ItemDef(
    id="energy_drink",
    name="Energy Drink",
    kind=ItemKind.CONSUMABLE,
    description="Doubles speed for 5 seconds.",
    color=(255, 220, 50),
    effect_duration=3.0,
    icon_char="⚡",
))

DOG_REPELLENT = _reg(ItemDef(
    id="dog_repellent",
    name="Dog Repellent",
    kind=ItemKind.CONSUMABLE,
    description="Repels all nearby dogs for 8 seconds.",
    color=(150, 220, 150),
    effect_duration=2.5,
    icon_char="🐾",
))

PIZZA_SHIELD = _reg(ItemDef(
    id="pizza_shield",
    name="Pizza Shield",
    kind=ItemKind.CONSUMABLE,
    description="Temporarily makes the player invincible to dog collisions.",
    color=(220, 100, 60),
    effect_duration=3.0,
    icon_char="🛡",
))


FAST_SNEAKERS = _reg(ItemDef(
    id="fast_sneakers",
    name="Fast Sneakers",
    kind=ItemKind.PERMANENT,
    description="Better shoes — increases base speed by 5.",
    color=(80, 160, 255),
    stat_bonus={"base_speed": 5},
    icon_char="👟",
))

BETTER_BIKE = _reg(ItemDef(
    id="better_bike",
    name="Better Bike",
    kind=ItemKind.PERMANENT,
    description="Improved bicycle — increases speed by 8 and improves handling.",
    color=(255, 140, 0),
    stat_bonus={"base_speed": 10, "handling": 1},
    icon_char="🚲",
))

CARGO_BAG = _reg(ItemDef(
    id="cargo_bag",
    name="Cargo Bag",
    kind=ItemKind.PERMANENT,
    description="Better bag — lets you carry more consumable items.",
    color=(160, 100, 200),
    stat_bonus={"max_consumables": 2},
    icon_char="🎒",
))
