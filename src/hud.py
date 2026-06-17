"""
HUD Module — all fonts loaded ONCE via src.fonts.F
"""
from __future__ import annotations
import pygame
import math
from typing import TYPE_CHECKING

from src.fonts import F

if TYPE_CHECKING:
    from src.player import Player
    from src.delivery import DeliveryManager

HUD_BG       = (20, 20, 30, 180)
HUD_TEXT     = (255, 255, 255)
HUD_ACCENT   = (255, 215,   0)
EFFECT_COLORS = {
    "speed_boost":   (255, 160,  40),
    "dog_repellent": (100, 255, 150),
    "pizza_shield":  (100, 200, 255),
}


class HUD:
    def __init__(self, screen_w: int, screen_h: int):
        self.screen_w = screen_w
        self.screen_h = screen_h

    def draw(self, surface: pygame.Surface,
             player: "Player",
             delivery: "DeliveryManager",
             elapsed: float) -> None:
        self._top_bar(surface, player, delivery, elapsed)
        self._inventory(surface, player)
        self._effects(surface, player)
        self._compass(surface, player, delivery)

    # ------------------------------------------------------------------
    def _top_bar(self, surface, player, delivery, elapsed):
        bar = pygame.Surface((self.screen_w, 44), pygame.SRCALPHA)
        bar.fill(HUD_BG)
        surface.blit(bar, (0, 0))

        # Score
        s = F.large.render(f"Score {player.score}", True, HUD_ACCENT)
        surface.blit(s, (12, 10))

        # Timer
        m, sec = divmod(int(elapsed), 60)
        t = F.large.render(f"{m:02d}:{sec:02d}", True, HUD_TEXT)
        surface.blit(t, (self.screen_w // 2 - t.get_width() // 2, 10))

        # Deliveries
        total = len(delivery.points)
        done  = sum(1 for p in delivery.points if p.delivered)
        d = F.large.render(f"Pizza {done}/{total}", True, HUD_TEXT)
        surface.blit(d, (self.screen_w - d.get_width() - 12, 10))

    def _inventory(self, surface, player):
        from src.items import ITEM_REGISTRY
        bar_h = 48
        bar_y = self.screen_h - bar_h
        bar   = pygame.Surface((self.screen_w, bar_h), pygame.SRCALPHA)
        bar.fill(HUD_BG)
        surface.blit(bar, (0, bar_y))

        lbl = F.small.render("INVENTORY", True, (180, 180, 180))
        surface.blit(lbl, (10, bar_y + 4))

        slot_sz = 36
        sx      = 10
        for item_id, count in player.inventory.all_items().items():
            item  = ITEM_REGISTRY[item_id]
            rect  = pygame.Rect(sx, bar_y + 6, slot_sz, slot_sz)
            pygame.draw.rect(surface, item.color, rect, border_radius=6)
            pygame.draw.rect(surface, (255, 255, 255), rect, 1, border_radius=6)
            icon = F.emoji_sm.render(item.icon_char, True, (255, 255, 255))
            surface.blit(icon, icon.get_rect(center=rect.center))
            if count > 1:
                badge = pygame.Rect(sx + slot_sz - 14, bar_y + slot_sz - 8, 14, 14)
                pygame.draw.rect(surface, (255, 220, 50), badge, border_radius=3)
                n = F.small.render(str(count), True, (0, 0, 0))
                surface.blit(n, (badge.x + 2, badge.y + 1))
            sx += slot_sz + 6

        hint = F.small.render("[1] Boost  [2] Repel  [3] Shield", True, (160, 160, 160))
        surface.blit(hint, (self.screen_w - hint.get_width() - 10, bar_y + 16))

    def _effects(self, surface, player):
        x, y = 12, 52
        for key, eff in player.effects.items():
            color = EFFECT_COLORS.get(key, (200, 200, 200))
            bar_w = 120
            bg    = pygame.Surface((bar_w, 20), pygame.SRCALPHA)
            bg.fill((*color, 60))
            surface.blit(bg, (x, y))
            pygame.draw.rect(surface, color, pygame.Rect(x, y, bar_w, 20), 1, border_radius=4)
            fw = int(bar_w * eff.remaining / eff.duration)
            if fw > 0:
                fs = pygame.Surface((fw, 20), pygame.SRCALPHA)
                fs.fill((*color, 90))
                surface.blit(fs, (x, y))
            lbl = F.small.render(
                f"{key.replace('_', ' ').title()} {eff.remaining:.1f}s",
                True, (255, 255, 255))
            surface.blit(lbl, (x + 4, y + 3))
            y += 24

    def _compass(self, surface, player, delivery):
        target = delivery.next_target()
        if not target:
            return
        dx = target.x - player.x
        dy = target.y - player.y
        dist = math.hypot(dx, dy)
        if dist < 1:
            return
        cx, cy = self.screen_w - 50, self.screen_h - 100
        angle  = math.atan2(dy, dx)
        ax     = cx + int(math.cos(angle) * 20)
        ay     = cy + int(math.sin(angle) * 20)
        pygame.draw.circle(surface, (20, 20, 30), (cx, cy), 26)
        pygame.draw.circle(surface, (255, 215, 0), (cx, cy), 26, 2)
        pygame.draw.line(surface, (255, 100, 100), (cx, cy), (ax, ay), 3)
        pygame.draw.circle(surface, (255, 100, 100), (ax, ay), 4)
        d = F.small.render(f"{int(dist)}px", True, (200, 200, 200))
        surface.blit(d, (cx - d.get_width() // 2, cy + 28))
