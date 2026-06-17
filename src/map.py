from __future__ import annotations
import pygame
import random
from typing import List, Tuple

TILE_ROAD  = 0
TILE_BLOCK = 1
TILE_DEPOT = 2
TILE_SIZE  = 48

COLOR_ROAD      = (55,  58,  68)
COLOR_ROAD_LINE = (75,  78,  88)
COLOR_BLOCK     = (42,  50,  60)
COLOR_BLOCK_WIN = (70,  88, 108)
COLOR_DEPOT     = (190,  55,  55)

MAP_COLS = 30
MAP_ROWS = 22


class Camera:
    def __init__(self, sw: int, sh: int, mw: int, mh: int):
        self.screen_w = sw;  self.screen_h = sh
        self.map_w    = mw;  self.map_h    = mh
        self.offset_x = 0;   self.offset_y = 0

    def update(self, tx: float, ty: float) -> None:
        self.offset_x = max(0, min(int(tx - self.screen_w // 2), self.map_w - self.screen_w))
        self.offset_y = max(0, min(int(ty - self.screen_h // 2), self.map_h - self.screen_h))

    def apply(self, rect: pygame.Rect) -> pygame.Rect:
        return rect.move(-self.offset_x, -self.offset_y)

    def world_to_screen(self, wx: float, wy: float) -> Tuple[int, int]:
        return (int(wx - self.offset_x), int(wy - self.offset_y))

    def screen_to_world(self, sx: int, sy: int) -> Tuple[float, float]:
        return (sx + self.offset_x, sy + self.offset_y)


class CityMap:
    def __init__(self, cols: int = MAP_COLS, rows: int = MAP_ROWS, seed=None):
        self.cols = cols
        self.rows = rows
        if seed is not None:
            random.seed(seed)
        self.grid       = self._generate()
        self.pixel_w    = cols * TILE_SIZE
        self.pixel_h    = rows * TILE_SIZE
        self._tile_surf = self._bake()

    def _generate(self) -> List[List[int]]:
        grid = [[TILE_BLOCK] * self.cols for _ in range(self.rows)]

        r, h_streets = 1, []
        while r < self.rows - 1:
            h_streets.append(r)
            r += random.randint(3, 5)
        if (self.rows - 2) not in h_streets:
            h_streets.append(self.rows - 2)

        c, v_streets = 1, []
        while c < self.cols - 1:
            v_streets.append(c)
            c += random.randint(3, 5)
        if (self.cols - 2) not in v_streets:
            v_streets.append(self.cols - 2)

        h_set = set(h_streets)
        v_set = set(v_streets)

        for r in range(self.rows):
            for c in range(self.cols):
                if r in h_set or c in v_set:
                    grid[r][c] = TILE_ROAD
                if r in h_set and h_streets.index(r) % 2 == 0:
                    if r + 1 < self.rows:
                        grid[r + 1][c] = TILE_ROAD
                if c in v_set and v_streets.index(c) % 2 == 0:
                    if c + 1 < self.cols:
                        grid[r][c + 1] = TILE_ROAD

        road_tiles = [(rr, cc) for rr in range(self.rows)
                      for cc in range(self.cols) if grid[rr][cc] == TILE_ROAD]
        depot = random.choice(road_tiles)
        grid[depot[0]][depot[1]] = TILE_DEPOT
        self.depot_tile = depot
        return grid

    def is_walkable(self, row: int, col: int) -> bool:
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return self.grid[row][col] != TILE_BLOCK
        return False

    def walkability_grid(self) -> List[List[int]]:
        return [[0 if cell != TILE_BLOCK else 1 for cell in row]
                for row in self.grid]

    def tile_center_px(self, row: int, col: int) -> Tuple[float, float]:
        return (col * TILE_SIZE + TILE_SIZE // 2,
                row * TILE_SIZE + TILE_SIZE // 2)

    def pixel_to_tile(self, x: float, y: float) -> Tuple[int, int]:
        return (int(y // TILE_SIZE), int(x // TILE_SIZE))

    def random_road_tile(self) -> Tuple[int, int]:
        road = [(r, c) for r in range(self.rows) for c in range(self.cols)
                if self.grid[r][c] == TILE_ROAD]
        return random.choice(road)

    def _bake(self) -> pygame.Surface:
        surf = pygame.Surface((self.pixel_w, self.pixel_h))
        surf.fill(COLOR_BLOCK)
        depot_font = pygame.font.SysFont("segoe ui emoji", 20, bold=True)

        for r in range(self.rows):
            for c in range(self.cols):
                rect = pygame.Rect(c * TILE_SIZE, r * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                tile = self.grid[r][c]
                if tile == TILE_ROAD:
                    pygame.draw.rect(surf, COLOR_ROAD, rect)
                    mid_x, mid_y = rect.centerx, rect.centery
                    pygame.draw.line(surf, COLOR_ROAD_LINE,
                                     (rect.left, mid_y), (rect.right, mid_y), 1)
                    pygame.draw.line(surf, COLOR_ROAD_LINE,
                                     (mid_x, rect.top), (mid_x, rect.bottom), 1)
                elif tile == TILE_BLOCK:
                    pygame.draw.rect(surf, COLOR_BLOCK, rect)
                    pygame.draw.rect(surf, COLOR_BLOCK_WIN, rect.inflate(-10, -10))
                    pygame.draw.rect(surf, (28, 33, 40), rect, 1)
                elif tile == TILE_DEPOT:
                    pygame.draw.rect(surf, COLOR_DEPOT, rect)
                    lbl = depot_font.render("🍕", True, (255, 255, 255))
                    surf.blit(lbl, lbl.get_rect(center=rect.center))
        return surf

    def draw(self, surface: pygame.Surface, camera: Camera) -> None:
        surface.blit(self._tile_surf, (-camera.offset_x, -camera.offset_y))
