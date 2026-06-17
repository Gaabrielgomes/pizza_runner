from __future__ import annotations
import pygame
import math
from typing import Optional
from src.fonts import F

TEXT_OK = (80, 220, 100)


def _overlay(surface: pygame.Surface, alpha: int = 160) -> None:
    ov = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    ov.fill((10, 10, 20, alpha))
    surface.blit(ov, (0, 0))


def _cx(surface: pygame.Surface, text_surf: pygame.Surface, y: int) -> None:
    surface.blit(text_surf,
                 (surface.get_width() // 2 - text_surf.get_width() // 2, y))


def _fmt(s: float) -> str:
    m = int(s) // 60; sec = int(s) % 60
    return f"{m:02d}:{sec:02d}"


def draw_menu(surface: pygame.Surface, w: int, h: int,
              best_time: Optional[float] = None,
              username: Optional[str] = None) -> None:
    t = pygame.time.get_ticks() / 1000
    bg = (int(20 + 10*math.sin(t*.3)), int(20+8*math.sin(t*.4)), int(40+15*math.sin(t*.2)))
    surface.fill(bg)
    for i in range(0, w, 80):
        off = int(t * 60) % 80
        pygame.draw.line(surface, (50, 50, 70), (i - off, 0), (i - off, h), 2)
    _overlay(surface, 120)

    emoji_y = h // 2 - 180 + int(12 * math.sin(t * 2))
    _cx(surface, F.emoji_xl.render("🍕", True, (255, 255, 255)), emoji_y)
    _cx(surface, F.title.render("PIZZA RUNNER", True, (255, 215, 0)), h // 2 - 110)
    _cx(surface, F.xlarge.render("Deliver pizzas — survive the dogs!", True, (200, 200, 220)), h // 2 - 30)

    # Controls card
    cw, ch = 480, 160
    cx_x, cy_y = w // 2 - cw // 2, h // 2 + 20
    card = pygame.Surface((cw, ch), pygame.SRCALPHA)
    card.fill((255, 255, 255, 18))
    surface.blit(card, (cx_x, cy_y))
    pygame.draw.rect(surface, (255, 215, 0, 80), (cx_x, cy_y, cw, ch), 1, border_radius=8)

    controls = [("WASD / Arrows","Move"), ("1","Energy Drink ⚡"),
                ("2","Dog Repellent 🐾"), ("3","Pizza Shield 🛡"), ("ESC","Pause")]
    for i, (k, a) in enumerate(controls):
        kl = F.small.render(f"[{k}]", True, (255, 215, 0))
        al = F.small.render(a,        True, (220, 220, 220))
        surface.blit(kl, (cx_x + 20,  cy_y + 14 + i * 26))
        surface.blit(al, (cx_x + 180, cy_y + 14 + i * 26))

    if best_time is not None:
        bt = F.small.render(f"Best time: {_fmt(best_time)}", True, (150, 255, 150))
        _cx(surface, bt, cy_y + ch + 10)

    user_str = (f"Logged in as: {username}  |  [L] Switch user"
                if username else "Guest mode — scores not saved  |  [L] Login")
    ul = F.small.render(user_str, True, (150, 200, 255) if username else (180, 140, 80))
    _cx(surface, ul, cy_y + ch + 28)

    if int(t * 2) % 2 == 0:
        _cx(surface, F.xlarge.render("▶  PRESS ENTER TO START  ◀", True, (255, 215, 0)), h - 60)

    algo = F.small.render("TSP: Held-Karp (exact) | Pathfinding: A*", True, (80, 80, 100))
    surface.blit(algo, (10, h - 22))


def draw_pause(surface: pygame.Surface, w: int, h: int) -> None:
    _overlay(surface, 180)
    _cx(surface, F.huge.render("PAUSED", True, (255, 215, 0)), h // 2 - 80)
    for i, txt in enumerate(["[ESC]  Resume", "[R]    Restart", "[Q]    Main Menu"]):
        _cx(surface, F.medium.render(txt, True, (220, 220, 220)), h // 2 + i * 34)


def draw_win(surface: pygame.Surface, w: int, h: int,
             score: int, elapsed: float,
             best_time: Optional[float] = None,
             username: Optional[str] = None) -> None:
    _overlay(surface, 190)
    t = pygame.time.get_ticks() / 1000
    pulse = int(255 * abs(math.sin(t * 2)))
    _cx(surface, F.title.render("ALL DELIVERED!", True, (255, pulse, 50)), h // 2 - 160)
    _cx(surface, F.xlarge.render(f"Score: {score}", True, (255, 215, 0)), h // 2 - 70)
    _cx(surface, F.large.render(f"Time: {_fmt(elapsed)}", True, (200, 200, 255)), h // 2 - 20)
    if best_time is not None:
        is_new  = abs(elapsed - best_time) < 0.1
        bt_col  = TEXT_OK if is_new else (160, 160, 160)
        bt_txt  = f"Best: {_fmt(best_time)}" + ("  ← NEW BEST!" if is_new else "")
        _cx(surface, F.large.render(bt_txt, True, bt_col), h // 2 + 20)
    save = (F.small.render(f"✅  Score saved for {username}", True, TEXT_OK)
            if username else
            F.small.render("Guest — score not saved", True, (160, 130, 80)))
    _cx(surface, save, h // 2 + 72)
    if int(t * 2) % 2 == 0:
        _cx(surface, F.xlarge.render("ENTER — Next wave    Q — Menu", True, (255, 215, 0)), h - 60)


def draw_game_over(surface: pygame.Surface, w: int, h: int,
                   score: int, wave: int, elapsed: float,
                   best_time: Optional[float] = None,
                   username: Optional[str] = None) -> None:
    _overlay(surface, 210)
    t = pygame.time.get_ticks() / 1000

    _cx(surface, F.title.render("GAME OVER", True, (255, 60, 60)), h // 2 - 170)
    _cx(surface, F.emoji_xl.render("🐕", True, (255, 255, 255)), h // 2 - 100)

    lines = [
        (F.xlarge, f"Score: {score}",       (255, 215,  0)),
        (F.large,  f"Waves completed: {wave}", (200, 200, 255)),
        (F.large,  f"Time:  {_fmt(elapsed)}", (200, 200, 255)),
    ]
    for i, (font, txt, col) in enumerate(lines):
        _cx(surface, font.render(txt, True, col), h // 2 - 20 + i * 40)

    if best_time is not None:
        is_new  = abs(elapsed - best_time) < 0.1
        bt_col  = TEXT_OK if is_new else (160, 160, 160)
        bt_txt  = f"Best time: {_fmt(best_time)}" + ("  ← NEW BEST!" if is_new else "")
        _cx(surface, F.large.render(bt_txt, True, bt_col), h // 2 + 110)

    save = (F.small.render(f"✅  Score saved for {username}", True, TEXT_OK)
            if username else
            F.small.render("Guest — score not saved", True, (160, 130, 80)))
    _cx(surface, save, h // 2 + 148)

    if int(t * 2) % 2 == 0:
        _cx(surface, F.xlarge.render("ENTER — Play Again    Q — Menu", True, (255, 215, 0)), h - 60)
