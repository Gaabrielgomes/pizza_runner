from __future__ import annotations
import pygame
import math
from typing import Dict, Optional, TYPE_CHECKING

from src.map import CityMap, TILE_SIZE
from src.inventory import Inventory

if TYPE_CHECKING:
    from src.items import ItemDef

DEFAULT_STATS: Dict = {
    "base_speed":      155,
    "handling":          1,
    "max_consumables":   4,
}

EFFECT_SPEED_BOOST = "speed_boost"
EFFECT_DOG_REPEL   = "dog_repellent"
EFFECT_SHIELD      = "pizza_shield"

PLAYER_RADIUS = 15


class ActiveEffect:
    def __init__(self, key: str, duration: float):
        self.key      = key
        self.duration = duration
        self.elapsed  = 0.0

    @property
    def remaining(self) -> float:
        return max(0.0, self.duration - self.elapsed)

    @property
    def active(self) -> bool:
        return self.elapsed < self.duration

    def update(self, dt: float) -> None:
        self.elapsed += dt


class Player:
    def __init__(self, city: CityMap):
        self.city      = city
        self.inventory = Inventory()

        dr, dc = city.depot_tile
        cx, cy = city.tile_center_px(dr, dc)
        self.x: float = cx
        self.y: float = cy

        self.stats:   Dict = dict(DEFAULT_STATS)
        self.effects: Dict[str, ActiveEffect] = {}

        self.deliveries_made  = 0
        self.score            = 0
        self.facing_angle     = 0.0
        self.invincible_timer = 0.0
        self.INVINCIBLE_DURATION = 1.5
        self.alive  = True
        self.dead   = False

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(self.x - PLAYER_RADIUS, self.y - PLAYER_RADIUS,
                           PLAYER_RADIUS * 2, PLAYER_RADIUS * 2)

    @property
    def current_speed(self) -> float:
        speed = self.stats["base_speed"]
        if self._effect_active(EFFECT_SPEED_BOOST):
            speed *= 1.4
        return speed

    @property
    def is_shielded(self) -> bool:
        return self._effect_active(EFFECT_SHIELD)

    @property
    def dogs_repelled(self) -> bool:
        return self._effect_active(EFFECT_DOG_REPEL)

    @property
    def is_invincible(self) -> bool:
        return self.invincible_timer > 0 or self.is_shielded

    # ------------------------------------------------------------------
    def update(self, dt: float, keys) -> None:
        if self.dead:
            return
        self._update_effects(dt)
        self._handle_movement(dt, keys)
        if self.invincible_timer > 0:
            self.invincible_timer -= dt

    def _handle_movement(self, dt: float, keys) -> None:
        dx, dy = 0.0, 0.0
        if keys[pygame.K_w] or keys[pygame.K_UP]:    dy -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:  dy += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:  dx -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: dx += 1
        if dx == 0 and dy == 0:
            return
        length = math.hypot(dx, dy)
        dx, dy = dx / length, dy / length
        speed  = self.current_speed
        new_x  = self.x + dx * speed * dt
        new_y  = self.y + dy * speed * dt
        if self._walkable(new_x, self.y):
            self.x = new_x
        if self._walkable(self.x, new_y):
            self.y = new_y
        self.facing_angle = math.degrees(math.atan2(dy, dx))

    def _walkable(self, px: float, py: float) -> bool:
        for ox, oy in [(-PLAYER_RADIUS+2, -PLAYER_RADIUS+2),
                       ( PLAYER_RADIUS-2, -PLAYER_RADIUS+2),
                       (-PLAYER_RADIUS+2,  PLAYER_RADIUS-2),
                       ( PLAYER_RADIUS-2,  PLAYER_RADIUS-2)]:
            r = int((py + oy) // TILE_SIZE)
            c = int((px + ox) // TILE_SIZE)
            if not self.city.is_walkable(r, c):
                return False
        return True

    # ------------------------------------------------------------------
    def _effect_active(self, key: str) -> bool:
        eff = self.effects.get(key)
        return eff is not None and eff.active

    def _update_effects(self, dt: float) -> None:
        for eff in self.effects.values():
            eff.update(dt)
        self.effects = {k: v for k, v in self.effects.items() if v.active}

    def activate_item(self, item_id: str) -> bool:
        from src.items import ITEM_REGISTRY, ItemKind
        if not self.inventory.remove(item_id):
            return False
        item = ITEM_REGISTRY[item_id]
        if item.kind != ItemKind.CONSUMABLE:
            return False
        effect_map = {
            "energy_drink":  EFFECT_SPEED_BOOST,
            "dog_repellent": EFFECT_DOG_REPEL,
            "pizza_shield":  EFFECT_SHIELD,
        }
        ek = effect_map.get(item_id)
        if ek:
            self.effects[ek] = ActiveEffect(ek, item.effect_duration)
        return True

    def collect_item(self, item_def) -> bool:
        from src.items import ItemKind
        if item_def.kind == ItemKind.PERMANENT:
            self.inventory.add(item_def.id)
            self.stats = dict(DEFAULT_STATS)
            self.inventory.apply_permanents(self.stats)
        else:
            total = sum(v for k, v in self.inventory.all_items().items()
                        if k in ("energy_drink", "dog_repellent", "pizza_shield"))
            if total >= self.stats["max_consumables"]:
                return False
            self.inventory.add(item_def.id)
        return True

    def on_dog_collision(self) -> None:
        """Dog caught the player — trigger game over."""
        if self.is_invincible:
            return
        self.dead = True   # game over signal

    # ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface, camera) -> None:
        from src.sprites import draw_bike
        sx, sy = camera.world_to_screen(self.x, self.y)
        flicker = (self.invincible_timer > 0 and
                   int(self.invincible_timer * 10) % 2 == 0)
        draw_bike(
            surface, sx, sy,
            angle_deg  = self.facing_angle,
            boosted    = self._effect_active(EFFECT_SPEED_BOOST),
            shielded   = self._effect_active(EFFECT_SHIELD),
            repelling  = self._effect_active(EFFECT_DOG_REPEL),
            flicker    = flicker,
        )
        # Repel aura
        if self._effect_active(EFFECT_DOG_REPEL):
            aura = pygame.Surface((200, 200), pygame.SRCALPHA)
            pygame.draw.circle(aura, (100, 255, 150, 35), (100, 100), 80)
            surface.blit(aura, (sx - 100, sy - 100))
