from __future__ import annotations
import pygame
import math
import random
import threading
from typing import List, Tuple, Optional, Dict, TYPE_CHECKING

from src.map import CityMap, TILE_SIZE
from src.fonts import F

if TYPE_CHECKING:
    from src.player import Player

DELIVERY_RADIUS  = 20
DELIVERY_COLOR   = (255, 215,   0)
DELIVERED_COLOR  = (100, 200, 100)
ROUTE_COLOR      = (255, 180,   0, 160)
ROUTE_COLOR_CALC = (255, 100,   0, 120)
ROUTE_WIDTH      = 3
NEXT_COLOR       = (255, 100, 100)
MIN_TILE_DIST    = 6

OFF_ROUTE_DIST   = 80 
OFF_ROUTE_GRACE  = 1.2
REROUTE_COOLDOWN = 3.0


class DeliveryPoint:
    def __init__(self, tile: Tuple[int, int], city: CityMap, index: int):
        row, col        = tile
        self.tile       = tile
        self.x, self.y  = city.tile_center_px(row, col)
        self.index      = index
        self.delivered  = False
        self._pulse     = random.uniform(0, math.pi * 2)

    def update(self, dt: float) -> None:
        self._pulse += dt

    def collides_with_player(self, player: "Player") -> bool:
        return math.hypot(player.x - self.x, player.y - self.y) < DELIVERY_RADIUS + 8

    def draw(self, surface: pygame.Surface, camera, is_next: bool = False) -> None:
        sx, sy = camera.world_to_screen(self.x, self.y)
        if self.delivered:
            pygame.draw.circle(surface, DELIVERED_COLOR, (sx, sy), DELIVERY_RADIUS // 2)
            return
        pulse_r = DELIVERY_RADIUS + int(4 * math.sin(self._pulse * 3))
        color   = NEXT_COLOR if is_next else DELIVERY_COLOR
        ring    = pygame.Surface((pulse_r * 4, pulse_r * 4), pygame.SRCALPHA)
        pygame.draw.circle(ring, (*color[:3], 80), (pulse_r * 2, pulse_r * 2), pulse_r)
        surface.blit(ring, (sx - pulse_r * 2, sy - pulse_r * 2))
        pygame.draw.circle(surface, color, (sx, sy), DELIVERY_RADIUS)
        pygame.draw.circle(surface, (255, 255, 255), (sx, sy), DELIVERY_RADIUS, 2)
        icon = F.emoji_md.render("🍕", True, (255, 255, 255))
        surface.blit(icon, icon.get_rect(center=(sx, sy)))
        num  = F.num_small.render(str(self.index + 1), True, (0, 0, 0))
        surface.blit(num, (sx + DELIVERY_RADIUS - 8, sy - DELIVERY_RADIUS))


class DeliveryManager:
    def __init__(self, city: CityMap, count: int = 6):
        self.city         = city
        self.count        = count
        self.points: List[DeliveryPoint] = []
        self.tsp_tour:    List[int] = []
        self.route_order: List[int] = []
        self.current_stop = 0
        self._route_surface: Optional[pygame.Surface] = None
        self._road_paths:    List[List[Tuple[float, float]]] = []
        self._route_ready    = False
        self._walk_grid      = city.walkability_grid()
        self.wave            = 0

        self._route_waypoints: List[Tuple[float, float]] = []
        self._off_route_timer  = 0.0
        self._reroute_cooldown = 0.0
        self._rerouting        = False
        self._flash_timer      = 0.0

        self._start_new_batch()

    def _start_new_batch(self) -> None:
        self.points        = []
        self.current_stop  = 0
        self._route_ready  = False
        self._route_surface = None
        self._road_paths   = []
        self.tsp_tour      = []
        self.route_order   = []
        self._route_waypoints  = []
        self._off_route_timer  = 0.0
        self._reroute_cooldown = 0.0
        self._rerouting        = False
        self._flash_timer      = 0.0
        self._reroute_cooldown = 0.0
        self._rerouting        = False

        depot_row, depot_col = self.city.depot_tile
        used = {(depot_row, depot_col)}

        for i in range(self.count):
            placed = False
            for _ in range(500):
                tile     = self.city.random_road_tile()
                row, col = tile
                if tile in used:
                    continue
                if abs(row - depot_row) + abs(col - depot_col) < MIN_TILE_DIST:
                    continue
                if any(abs(row - ur) + abs(col - uc) < MIN_TILE_DIST for ur, uc in used):
                    continue
                used.add(tile)
                self.points.append(DeliveryPoint(tile, self.city, i))
                placed = True
                break
            if not placed:
                for _ in range(500):
                    tile = self.city.random_road_tile()
                    if tile not in used:
                        used.add(tile)
                        self.points.append(DeliveryPoint(tile, self.city, i))
                        break

        threading.Thread(target=self._run_tsp, daemon=True).start()

    def _run_tsp(self) -> None:
        from src.astar import astar
        from src.tsp   import TSP_EXACT_LIMIT, _held_karp, _nearest_neighbour, _two_opt

        walk      = self._walk_grid
        all_tiles = [self.city.depot_tile] + [p.tile for p in self.points]
        n         = len(all_tiles)

        cache: Dict[Tuple[int,int], Optional[List[Tuple[int,int]]]] = {}
        for i in range(n):
            for j in range(i + 1, n):
                cache[(i, j)] = astar(walk, all_tiles[i], all_tiles[j])

        def get_path(i, j):
            if i == j:
                return [all_tiles[i]]
            if i < j:
                return cache.get((i, j))
            p = cache.get((j, i))
            return p[::-1] if p else None

        dist = [[0.0] * n for _ in range(n)]
        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                p = get_path(i, j)
                dist[i][j] = float(len(p) - 1) if p else float("inf")

        if n <= TSP_EXACT_LIMIT:
            tour = _held_karp(dist, n)
        else:
            tour = _two_opt(_nearest_neighbour(dist, n), dist)

        route_order = [idx - 1 for idx in tour
                       if idx != 0 and idx <= len(self.points)]

        road_paths: List[List[Tuple[float, float]]] = []
        for k in range(len(tour) - 1):
            tiles  = get_path(tour[k], tour[k + 1]) or [all_tiles[tour[k]], all_tiles[tour[k+1]]]
            road_paths.append([self.city.tile_center_px(r, c) for r, c in tiles])

        surf = self._bake_surface(road_paths)

        self.tsp_tour       = tour
        self.route_order    = route_order
        self._road_paths    = road_paths
        self._route_surface = surf
        self._route_ready   = True
        self._route_waypoints = self._build_waypoints(road_paths)

    def _bake_surface(self, road_paths) -> pygame.Surface:
        city = self.city
        surf = pygame.Surface((city.pixel_w, city.pixel_h), pygame.SRCALPHA)
        for seg in road_paths:
            if len(seg) < 2:
                continue
            pts = [(int(x), int(y)) for x, y in seg]
            pygame.draw.lines(surf, ROUTE_COLOR, False, pts, ROUTE_WIDTH)
            mid = len(pts) // 2
            if mid > 0:
                ax, ay = pts[mid - 1]
                bx, by = pts[mid]
                angle  = math.atan2(by - ay, bx - ax)
                for da in (-0.5, 0.5):
                    ex = int(bx - 10 * math.cos(angle + da))
                    ey = int(by - 10 * math.sin(angle + da))
                    pygame.draw.line(surf, ROUTE_COLOR, (bx, by), (ex, ey), 2)
        return surf

    def _build_waypoints(
        self, road_paths: List[List[Tuple[float, float]]]
    ) -> List[Tuple[float, float]]:
        pts: List[Tuple[float, float]] = []
        for seg in road_paths:
            pts.extend(seg)
        return pts

    def _dist_to_route(self, px: float, py: float) -> float:
        wps = self._route_waypoints
        if len(wps) < 2:
            return 0.0
        min_d = float("inf")
        for i in range(len(wps) - 1):
            ax, ay = wps[i]
            bx, by = wps[i + 1]
            abx, aby = bx - ax, by - ay
            len_sq   = abx * abx + aby * aby
            if len_sq < 1e-6:
                d = math.hypot(px - ax, py - ay)
            else:
                t   = max(0.0, min(1.0, ((px - ax) * abx + (py - ay) * aby) / len_sq))
                cx  = ax + t * abx
                cy  = ay + t * aby
                d   = math.hypot(px - cx, py - cy)
            if d < min_d:
                min_d = d
        return min_d

    def _trigger_reroute(self, player: "Player") -> None:
        if self._rerouting or not self.route_order:
            return
        if self.current_stop >= len(self.route_order):
            return

        self._rerouting   = True
        self._flash_timer = 0.0

        player_tile = self.city.pixel_to_tile(player.x, player.y)
        remaining   = self.route_order[self.current_stop:]
        remaining_tiles = [self.points[i].tile for i in remaining]
        walk_grid   = self._walk_grid
        city        = self.city

        def _worker():
            from src.astar import astar

            pr = max(0, min(player_tile[0], city.rows - 1))
            pc = max(0, min(player_tile[1], city.cols - 1))
            if not city.is_walkable(pr, pc):
                best, best_d = (pr, pc), float("inf")
                for dr in range(-3, 4):
                    for dc in range(-3, 4):
                        r2, c2 = pr + dr, pc + dc
                        if city.is_walkable(r2, c2):
                            d = abs(dr) + abs(dc)
                            if d < best_d:
                                best, best_d = (r2, c2), d
                pr, pc = best
            safe_player_tile = (pr, pc)

            new_paths: List[List[Tuple[float, float]]] = []

            first_tile = remaining_tiles[0]
            path0 = astar(walk_grid, safe_player_tile, first_tile) or [safe_player_tile, first_tile]
            new_paths.append([city.tile_center_px(r, c) for r, c in path0])

            all_stops = [city.depot_tile] + [p.tile for p in self.points]
            for k in range(1, len(remaining_tiles)):
                a_tile = remaining_tiles[k - 1]
                b_tile = remaining_tiles[k]
                path   = astar(walk_grid, a_tile, b_tile) or [a_tile, b_tile]
                new_paths.append([city.tile_center_px(r, c) for r, c in path])

            surf = self._bake_surface(new_paths)

            self._road_paths      = new_paths
            self._route_surface   = surf
            self._route_waypoints = self._build_waypoints(new_paths)
            self._rerouting       = False
            self._off_route_timer = 0.0

        threading.Thread(target=_worker, daemon=True).start()

    def update(self, dt: float, player: "Player") -> None:
        for dp in self.points:
            dp.update(dt)

        if self._rerouting:
            self._flash_timer += dt

        if self._reroute_cooldown > 0:
            self._reroute_cooldown -= dt

        if not self.route_order or self.current_stop >= len(self.route_order):
            if self._route_ready and self.current_stop >= len(self.route_order) and self.points:
                if all(p.delivered for p in self.points):
                    self.wave += 1
                    player.score += 200 * self.wave
                    self._start_new_batch()
            return

        next_pt = self.points[self.route_order[self.current_stop]]
        if not next_pt.delivered and next_pt.collides_with_player(player):
            next_pt.delivered = True
            self.current_stop += 1
            player.deliveries_made += 1
            player.score += 100
            if self._road_paths and self.current_stop < len(self._road_paths):
                remaining_paths = self._road_paths[self.current_stop:]
                self._route_waypoints = self._build_waypoints(remaining_paths)
            self._off_route_timer = 0.0
            return

        if (self._route_ready and not self._rerouting
                and self._reroute_cooldown <= 0
                and self._route_waypoints):
            dist_off = self._dist_to_route(player.x, player.y)
            if dist_off > OFF_ROUTE_DIST:
                self._off_route_timer += dt
                if self._off_route_timer >= OFF_ROUTE_GRACE:
                    self._reroute_cooldown = REROUTE_COOLDOWN
                    self._trigger_reroute(player)
            else:
                self._off_route_timer = 0.0

    def next_target(self) -> Optional[DeliveryPoint]:
        if self.route_order and self.current_stop < len(self.route_order):
            return self.points[self.route_order[self.current_stop]]
        return None

    def draw_route(self, surface: pygame.Surface, camera) -> None:
        if not self._route_ready:
            lbl = F.small.render("Calculating optimal route…", True, (200, 200, 100))
            surface.blit(lbl, (10, 50))
            return

        if self._route_surface:
            surface.blit(self._route_surface, (-camera.offset_x, -camera.offset_y))

        if self._rerouting:
            alpha = int(80 + 60 * math.sin(self._flash_timer * 8))
            lbl   = F.small.render("⟳ Recalculating…", True, (255, 140, 0))
            bg    = pygame.Surface((lbl.get_width() + 16, lbl.get_height() + 8),
                                   pygame.SRCALPHA)
            bg.fill((40, 20, 0, alpha))
            surface.blit(bg,  (8, 50))
            surface.blit(lbl, (16, 54))

        elif self._off_route_timer > 0.3:
            alpha = int(60 + 40 * math.sin(self._off_route_timer * 6))
            lbl   = F.small.render("⚠ Off route", True, (255, 200, 0))
            surface.blit(lbl, (16, 54))

    def draw_points(self, surface: pygame.Surface, camera) -> None:
        next_t = self.next_target()
        for dp in self.points:
            dp.draw(surface, camera, is_next=(dp is next_t))
