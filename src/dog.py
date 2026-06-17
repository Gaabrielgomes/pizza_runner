from __future__ import annotations
import pygame
import random
import math
from enum import Enum, auto
from typing import List, Optional, Tuple, TYPE_CHECKING

from src.map import CityMap, TILE_SIZE
from src.astar import astar

if TYPE_CHECKING:
    from src.player import Player

DOG_RADIUS       = 12
DOG_SPEED        = 125
PATROL_SPEED     = 90
CHASE_DIST       = 520
RECALC_INTERVAL  = 0.20
STUN_DURATION    = 2.5
REPEL_DIST       = 10


class DogState(Enum):
    PATROL  = auto()
    CHASE   = auto()
    STUNNED = auto()
    FLEE    = auto()


class Dog:
    def __init__(self, city: CityMap, spawn_tile: Tuple[int, int],
                 walk_grid: List[List[int]], recalc_offset: float = 0.0):
        self.city       = city
        self.walk_grid  = walk_grid

        row, col        = spawn_tile
        cx, cy          = city.tile_center_px(row, col)
        self.x: float   = cx
        self.y: float   = cy

        self.state       = DogState.PATROL
        self.path: List[Tuple[int, int]] = []
        self.recalc_timer = recalc_offset
        self.stun_timer   = 0.0
        self._facing_left = False

        self._set_patrol_target()

    def update(self, dt: float, player: "Player") -> None:
        dist = self._dist_to(player.x, player.y)

        if self.state == DogState.STUNNED:
            self.stun_timer -= dt
            if self.stun_timer <= 0:
                self.state = DogState.PATROL
                self._set_patrol_target()
            return

        if player.dogs_repelled:
            self.state = DogState.FLEE
        elif dist < CHASE_DIST:
            if self.state != DogState.CHASE:
                self.state        = DogState.CHASE
                self.path         = []
                self.recalc_timer = 0.0
        else:
            if self.state != DogState.PATROL:
                self.state = DogState.PATROL
                self._set_patrol_target()

        if self.state == DogState.CHASE:
            self._chase(dt, player)
        elif self.state == DogState.PATROL:
            self._patrol(dt)
        elif self.state == DogState.FLEE:
            self._flee(dt, player)

    def stun(self) -> None:
        self.state      = DogState.STUNNED
        self.stun_timer = STUN_DURATION
        self.path       = []

    def collides_with_player(self, player: "Player") -> bool:
        return self._dist_to(player.x, player.y) < (DOG_RADIUS + 12)

    def _chase(self, dt: float, player: "Player") -> None:
        self.recalc_timer -= dt
        if self.recalc_timer <= 0:
            self.recalc_timer = RECALC_INTERVAL
            self._recalc_path_to(player.x, player.y)
        self._follow_path(dt, DOG_SPEED)

    def _patrol(self, dt: float) -> None:
        if not self.path:
            self._set_patrol_target()
        self._follow_path(dt, PATROL_SPEED)

    def _flee(self, dt: float, player: "Player") -> None:
        dx = self.x - player.x
        dy = self.y - player.y
        dist = math.hypot(dx, dy) or 1
        nx, ny = dx / dist, dy / dist
        new_x = self.x + nx * PATROL_SPEED * 1.2 * dt
        new_y = self.y + ny * PATROL_SPEED * 1.2 * dt
        r, c  = self.city.pixel_to_tile(new_x, new_y)
        if self.city.is_walkable(r, c):
            self.x, self.y = new_x, new_y

    def _follow_path(self, dt: float, speed: float) -> None:
        if not self.path:
            return
        tr, tc   = self.path[0]
        tx, ty   = self.city.tile_center_px(tr, tc)
        dx, dy   = tx - self.x, ty - self.y
        dist     = math.hypot(dx, dy)
        if dist < 4:
            self.path.pop(0)
            return
        nx, ny   = dx / dist, dy / dist
        self._facing_left = nx < 0
        self.x  += nx * speed * dt
        self.y  += ny * speed * dt

    def _recalc_path_to(self, tx: float, ty: float) -> None:
        start  = self.city.pixel_to_tile(self.x, self.y)
        goal   = self.city.pixel_to_tile(tx, ty)
        result = astar(self.walk_grid, start, goal)
        self.path = result[1:] if result else []

    def _set_patrol_target(self) -> None:
        tile = self.city.random_road_tile()
        self._recalc_path_to(*self.city.tile_center_px(*tile))

    def _dist_to(self, ox: float, oy: float) -> float:
        return math.hypot(self.x - ox, self.y - oy)

    def draw(self, surface: pygame.Surface, camera) -> None:
        from src.sprites import draw_dog
        sx, sy = camera.world_to_screen(self.x, self.y)
        w, h   = surface.get_size()
        if not (-20 < sx < w + 20 and -20 < sy < h + 20):
            return
        draw_dog(
            surface, sx, sy,
            chasing      = (self.state == DogState.CHASE),
            stunned      = (self.state == DogState.STUNNED),
            facing_left  = self._facing_left,
        )


class DogPack:
    def __init__(self, city: CityMap, count: int = 5):
        self.dogs: List[Dog] = []
        shared_grid = city.walkability_grid()
        self._spawn(city, count, shared_grid)

    def _spawn(self, city: CityMap, count: int,
               shared_grid: List[List[int]]) -> None:
        depot_row, depot_col = city.depot_tile
        stagger = RECALC_INTERVAL / max(count, 1)
        for i in range(count):
            for _ in range(300):
                tile     = city.random_road_tile()
                row, col = tile
                if abs(row - depot_row) + abs(col - depot_col) > 6:
                    break
            self.dogs.append(Dog(city, tile, shared_grid,
                                 recalc_offset=i * stagger))

    def update(self, dt: float, player: "Player") -> None:
        repelled = player.dogs_repelled
        for dog in self.dogs:
            if repelled and dog.state != DogState.STUNNED:
                dog.stun()
            dog.update(dt, player)
        if not player.is_invincible:
            for dog in self.dogs:
                if dog.state != DogState.STUNNED and dog.collides_with_player(player):
                    player.on_dog_collision()
                    break

    def draw(self, surface: pygame.Surface, camera) -> None:
        for dog in self.dogs:
            dog.draw(surface, camera)
