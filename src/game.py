from __future__ import annotations
import pygame
import sys
from enum import Enum, auto
from typing import Optional

from src.map         import CityMap, Camera
from src.player      import Player
from src.dog         import DogPack
from src.delivery    import DeliveryManager
from src.world_items import WorldItemManager
from src.hud         import HUD
from src.screens     import draw_menu, draw_pause, draw_game_over
from src.database    import Database
from src.auth_screen import run_auth_screen

SCREEN_W       = 1100
SCREEN_H       = 600
FPS            = 60
TITLE          = "Pizza Runner 🍕"
DOG_COUNT      = 5
DELIVERY_COUNT = 5
ITEM_COUNT     = 3


class GameState(Enum):
    MENU      = auto()
    PLAYING   = auto()
    PAUSED    = auto()
    GAME_OVER = auto()


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        self.clock  = pygame.time.Clock()
        self.state  = GameState.MENU
        self.elapsed   = 0.0
        self.best_time: Optional[float] = None

        self.db           = Database.try_connect()
        self.current_user = None
        self.current_user = run_auth_screen(self.screen, self.db)
        if self.current_user and self.db:
            self.best_time = self.db.best_time(self.current_user.id)

        self.city     = None
        self.camera   = None
        self.player   = None
        self.dogs     = None
        self.delivery = None
        self.items    = None
        self.hud      = HUD(SCREEN_W, SCREEN_H)

    def run(self) -> None:
        while True:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            self._handle_events()
            if self.state == GameState.PLAYING:
                self._update(dt)
            self._draw()
            pygame.display.flip()

    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._quit()
            if event.type == pygame.KEYDOWN:
                self._key(event.key)

    def _key(self, key: int) -> None:
        if self.state == GameState.MENU:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self._start()
            elif key == pygame.K_l:
                self.current_user = run_auth_screen(self.screen, self.db)
                if self.current_user and self.db:
                    self.best_time = self.db.best_time(self.current_user.id)

        elif self.state == GameState.PLAYING:
            if key == pygame.K_ESCAPE:
                self.state = GameState.PAUSED
            elif key == pygame.K_1:
                self.player.activate_item("energy_drink")
            elif key == pygame.K_2:
                self.player.activate_item("dog_repellent")
            elif key == pygame.K_3:
                self.player.activate_item("pizza_shield")

        elif self.state == GameState.PAUSED:
            if key == pygame.K_ESCAPE:
                self.state = GameState.PLAYING
            elif key == pygame.K_r:
                self._start()
            elif key == pygame.K_q:
                self.state = GameState.MENU

        elif self.state == GameState.GAME_OVER:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self._start()
            elif key == pygame.K_q:
                self.state = GameState.MENU

    def _start(self) -> None:
        self.city     = CityMap()
        self.camera   = Camera(SCREEN_W, SCREEN_H, self.city.pixel_w, self.city.pixel_h)
        self.player   = Player(self.city)
        self.dogs     = DogPack(self.city, count=DOG_COUNT)
        self.delivery = DeliveryManager(self.city, count=DELIVERY_COUNT)
        self.items    = WorldItemManager(self.city, count=ITEM_COUNT)
        self.elapsed  = 0.0
        self.state    = GameState.PLAYING

    def _on_game_over(self) -> None:
        if self.db and self.current_user:
            try:
                self.db.save_score(self.current_user.id,
                                   self.player.score, self.elapsed)
                self.best_time = self.db.best_time(self.current_user.id)
            except Exception:
                pass
        else:
            if self.best_time is None or self.elapsed < self.best_time:
                self.best_time = self.elapsed
        self.state = GameState.GAME_OVER

    def _quit(self) -> None:
        if self.db:
            self.db.close()
        pygame.quit()
        sys.exit()

    def _update(self, dt: float) -> None:
        self.elapsed += dt
        keys = pygame.key.get_pressed()
        self.player.update(dt, keys)
        self.camera.update(self.player.x, self.player.y)
        self.dogs.update(dt, self.player)
        self.items.update(dt, self.player)
        self.items.respawn_if_needed(min_count=4)
        self.delivery.update(dt, self.player)

        if self.player.dead:
            self._on_game_over()

    def _draw(self) -> None:
        self.screen.fill((20, 20, 30))

        if self.state == GameState.MENU:
            username = self.current_user.username if self.current_user else None
            draw_menu(self.screen, SCREEN_W, SCREEN_H, self.best_time, username)
            return

        if self.city:
            self.city.draw(self.screen, self.camera)
            self.delivery.draw_route(self.screen, self.camera)
            self.items.draw(self.screen, self.camera)
            self.delivery.draw_points(self.screen, self.camera)
            self.dogs.draw(self.screen, self.camera)
            self.player.draw(self.screen, self.camera)
            self.hud.draw(self.screen, self.player, self.delivery, self.elapsed)

        if self.state == GameState.PAUSED:
            draw_pause(self.screen, SCREEN_W, SCREEN_H)

        if self.state == GameState.GAME_OVER:
            username = self.current_user.username if self.current_user else None
            draw_game_over(self.screen, SCREEN_W, SCREEN_H,
                           self.player.score,
                           self.delivery.wave,
                           self.elapsed,
                           self.best_time,
                           username)
