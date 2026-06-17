from __future__ import annotations
import pygame
import math
import random
from typing import List, Tuple, TYPE_CHECKING

from src.map import CityMap, TILE_SIZE
from src.items import (ITEM_REGISTRY, ItemDef,
                       ENERGY_DRINK, DOG_REPELLENT, PIZZA_SHIELD,
                       FAST_SNEAKERS, BETTER_BIKE, CARGO_BAG)
from src.fonts import F

if TYPE_CHECKING:
    from src.player import Player

PICKUP_RADIUS = 18
BOB_SPEED     = 2.0

SPAWN_TABLE = [
    (ENERGY_DRINK,  30),
    (DOG_REPELLENT, 20),
    (PIZZA_SHIELD,  20),
    (FAST_SNEAKERS, 10),
    (BETTER_BIKE,   10),
    (CARGO_BAG,     10),
]
_WEIGHTS = [w for _, w in SPAWN_TABLE]
_ITEMS   = [i for i, _ in SPAWN_TABLE]


class WorldItem:
    def __init__(self, item_def: ItemDef, tile: Tuple[int, int], city: CityMap):
        self.item_def = item_def
        row, col      = tile
        self.x, self.y = city.tile_center_px(row, col)
        self.alive    = True
        self._time    = random.uniform(0, math.pi * 2)

    def update(self, dt: float) -> None:
        self._time += dt

    def _draw_y(self) -> float:
        return self.y + math.sin(self._time * BOB_SPEED) * 4

    def collides_with_player(self, player: "Player") -> bool:
        return math.hypot(player.x - self.x, player.y - self._draw_y()) < PICKUP_RADIUS + 8

    def draw(self, surface: pygame.Surface, camera) -> None:
        dy = self._draw_y()
        sx, sy = camera.world_to_screen(self.x, dy)
        w, h   = surface.get_size()
        if not (-PICKUP_RADIUS*3 < sx < w + PICKUP_RADIUS*3 and
                -PICKUP_RADIUS*3 < sy < h + PICKUP_RADIUS*3):
            return

        r, g, b = self.item_def.color
        alpha   = int(80 + 40 * math.sin(self._time * BOB_SPEED))
        glow    = pygame.Surface((PICKUP_RADIUS * 4, PICKUP_RADIUS * 4), pygame.SRCALPHA)
        pygame.draw.circle(glow, (r, g, b, alpha),
                           (PICKUP_RADIUS * 2, PICKUP_RADIUS * 2), PICKUP_RADIUS * 2)
        surface.blit(glow, (sx - PICKUP_RADIUS * 2, sy - PICKUP_RADIUS * 2))
        pygame.draw.circle(surface, self.item_def.color, (sx, sy), PICKUP_RADIUS)
        pygame.draw.circle(surface, (255, 255, 255), (sx, sy), PICKUP_RADIUS, 2)
        icon = F.emoji_sm.render(self.item_def.icon_char, True, (255, 255, 255))
        surface.blit(icon, icon.get_rect(center=(sx, sy)))


class WorldItemManager:
    def __init__(self, city: CityMap, count: int = 8):
        self.city  = city
        self.items: List[WorldItem] = []
        self._spawn(count)

    def _spawn(self, count: int) -> None:
        dr, dc = self.city.depot_tile
        for _ in range(count):
            tile     = self._far_tile(dr, dc)
            item_def = random.choices(_ITEMS, weights=_WEIGHTS, k=1)[0]
            self.items.append(WorldItem(item_def, tile, self.city))

    def _far_tile(self, avoid_r: int, avoid_c: int, min_dist: int = 3) -> Tuple[int, int]:
        for _ in range(200):
            tile     = self.city.random_road_tile()
            row, col = tile
            if abs(row - avoid_r) + abs(col - avoid_c) >= min_dist:
                return tile
        return self.city.random_road_tile()

    def update(self, dt: float, player: "Player") -> None:
        for item in self.items:
            item.update(dt)
            if item.alive and item.collides_with_player(player):
                if player.collect_item(item.item_def):
                    item.alive = False
        self.items = [i for i in self.items if i.alive]

    def draw(self, surface: pygame.Surface, camera) -> None:
        for item in self.items:
            item.draw(surface, camera)

    def respawn_if_needed(self, min_count: int = 4) -> None:
        dr, dc = self.city.depot_tile
        while len(self.items) < min_count:
            tile     = self._far_tile(dr, dc)
            item_def = random.choices(_ITEMS, weights=_WEIGHTS, k=1)[0]
            self.items.append(WorldItem(item_def, tile, self.city))
