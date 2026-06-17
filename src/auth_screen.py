from __future__ import annotations
import pygame
import sys
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from src.database import Database, UserRecord

BG          = (18,  20,  35)
PANEL_BG    = (28,  32,  50)
BORDER      = (70,  80, 120)
BORDER_ACT  = (255, 215,  0)
TEXT        = (220, 220, 240)
TEXT_DIM    = (120, 120, 150)
TEXT_ERROR  = (255,  80,  80)
TEXT_OK     = ( 80, 220, 100)
ACCENT      = (255, 215,   0)
BTN_BG      = ( 50,  60,  95)
BTN_HOVER   = ( 70,  85, 135)
BTN_TEXT    = (255, 255, 255)

PANEL_W = 440
PANEL_H = 420


class InputBox:

    def __init__(self, x: int, y: int, w: int, h: int,
                 placeholder: str = "", password: bool = False):
        self.rect        = pygame.Rect(x, y, w, h)
        self.placeholder = placeholder
        self.password    = password
        self.text        = ""
        self.active      = False
        self._cursor_vis = True
        self._cursor_t   = 0.0

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)

        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif event.key not in (pygame.K_RETURN, pygame.K_TAB, pygame.K_ESCAPE):
                if len(self.text) < 40:
                    self.text += event.unicode

    def update(self, dt: float) -> None:
        self._cursor_t += dt
        if self._cursor_t >= 0.5:
            self._cursor_t   = 0.0
            self._cursor_vis = not self._cursor_vis

    def draw(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        border_col = BORDER_ACT if self.active else BORDER
        pygame.draw.rect(surface, PANEL_BG, self.rect, border_radius=6)
        pygame.draw.rect(surface, border_col, self.rect, 2, border_radius=6)

        display = ("•" * len(self.text)) if self.password else self.text
        if display:
            lbl = font.render(display, True, TEXT)
        else:
            lbl = font.render(self.placeholder, True, TEXT_DIM)

        surface.blit(lbl, (self.rect.x + 10, self.rect.y + self.rect.h // 2 - lbl.get_height() // 2))

        # Cursor
        if self.active and self._cursor_vis and display:
            cx = self.rect.x + 10 + lbl.get_width() + 2
            cy = self.rect.y + 8
            pygame.draw.line(surface, TEXT, (cx, cy), (cx, cy + self.rect.h - 16), 2)


def _draw_button(surface, rect: pygame.Rect, label: str,
                 font: pygame.font.Font, hovered: bool) -> None:
    color = BTN_HOVER if hovered else BTN_BG
    pygame.draw.rect(surface, color, rect, border_radius=8)
    pygame.draw.rect(surface, BORDER, rect, 1, border_radius=8)
    lbl = font.render(label, True, BTN_TEXT)
    surface.blit(lbl, lbl.get_rect(center=rect.center))


def run_auth_screen(screen: pygame.Surface, db: Optional["Database"]) -> Optional["UserRecord"]:
    clock  = pygame.time.Clock()
    sw, sh = screen.get_size()
    px     = sw // 2 - PANEL_W // 2
    py     = sh // 2 - PANEL_H // 2

    font_title  = pygame.font.SysFont("monospace", 22, bold=True)
    font_label  = pygame.font.SysFont("monospace", 15)
    font_input  = pygame.font.SysFont("monospace", 16)
    font_small  = pygame.font.SysFont("monospace", 13)

    tab       = 0
    msg       = ""
    msg_ok    = False

    if db is None:
        msg    = "⚠  No database — playing as guest"
        msg_ok = False

    def make_inputs():
        user_box = InputBox(px + 30, py + 130, PANEL_W - 60, 42,
                            placeholder="Username")
        pass_box = InputBox(px + 30, py + 196, PANEL_W - 60, 42,
                            placeholder="Password", password=True)
        conf_box = InputBox(px + 30, py + 262, PANEL_W - 60, 42,
                            placeholder="Confirm password", password=True)
        return user_box, pass_box, conf_box

    user_box, pass_box, conf_box = make_inputs()

    btn_action = pygame.Rect(px + 30,       py + 322, (PANEL_W - 75) // 2, 42)
    btn_switch = pygame.Rect(px + 30 + (PANEL_W - 75) // 2 + 15,
                             py + 322, (PANEL_W - 75) // 2, 42)
    btn_guest  = pygame.Rect(px + 30, py + 376, PANEL_W - 60, 34)

    tab_login_rect = pygame.Rect(px,              py + 58, PANEL_W // 2, 40)
    tab_reg_rect   = pygame.Rect(px + PANEL_W // 2, py + 58, PANEL_W // 2, 40)

    dt = 0.0

    while True:
        mx, my = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return None   

            for box in (user_box, pass_box, conf_box):
                box.handle_event(event)

            if event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
                boxes = [user_box, pass_box] + ([conf_box] if tab == 1 else [])
                for i, b in enumerate(boxes):
                    if b.active:
                        b.active = False
                        boxes[(i + 1) % len(boxes)].active = True
                        break

            if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                msg, msg_ok = _handle_action(
                    tab, db, user_box.text, pass_box.text, conf_box.text)
                if msg_ok:
                    result = db.login(user_box.text, pass_box.text) if db else None
                    if result:
                        return result

            if event.type == pygame.MOUSEBUTTONDOWN:
                if tab_login_rect.collidepoint(event.pos) and tab != 0:
                    tab = 0
                    msg = ""
                    user_box, pass_box, conf_box = make_inputs()
                elif tab_reg_rect.collidepoint(event.pos) and tab != 1:
                    tab = 1
                    msg = ""
                    user_box, pass_box, conf_box = make_inputs()

                if btn_action.collidepoint(event.pos) and db:
                    msg, msg_ok = _handle_action(
                        tab, db, user_box.text, pass_box.text, conf_box.text)
                    if msg_ok and tab == 0:
                        result = db.login(user_box.text, pass_box.text)
                        if result:
                            return result
                    elif msg_ok and tab == 1:
                        result = db.login(user_box.text, pass_box.text)
                        if result:
                            return result

                if btn_switch.collidepoint(event.pos):
                    tab = 1 - tab
                    msg = ""
                    user_box, pass_box, conf_box = make_inputs()

                if btn_guest.collidepoint(event.pos):
                    return None

        for box in (user_box, pass_box, conf_box):
            box.update(dt)

        # ── Draw ──────────────────────────────────────────────────────
        screen.fill(BG)

        # Panel shadow
        shadow = pygame.Rect(px + 6, py + 6, PANEL_W, PANEL_H)
        pygame.draw.rect(screen, (10, 10, 20), shadow, border_radius=14)

        # Panel
        panel = pygame.Rect(px, py, PANEL_W, PANEL_H)
        pygame.draw.rect(screen, PANEL_BG, panel, border_radius=12)
        pygame.draw.rect(screen, BORDER, panel, 2, border_radius=12)

        # Logo
        logo_font = pygame.font.SysFont("segoe ui emoji", 28)
        logo = logo_font.render("🍕 Pizza Runner", True, ACCENT)
        screen.blit(logo, logo.get_rect(centerx=sw // 2, y=py + 14))

        # Tabs
        for i, (rect, label) in enumerate(
                [(tab_login_rect, "Login"), (tab_reg_rect, "Register")]):
            bg = BORDER_ACT if tab == i else PANEL_BG
            tc = (0, 0, 0) if tab == i else TEXT_DIM
            pygame.draw.rect(screen, bg, rect)
            lbl = font_title.render(label, True, tc)
            screen.blit(lbl, lbl.get_rect(center=rect.center))
            pygame.draw.rect(screen, BORDER, rect, 1)

        # Field labels
        screen.blit(font_label.render("Username", True, TEXT_DIM), (px + 30, py + 112))
        screen.blit(font_label.render("Password", True, TEXT_DIM), (px + 30, py + 178))
        if tab == 1:
            screen.blit(font_label.render("Confirm", True, TEXT_DIM), (px + 30, py + 244))

        # Input boxes
        user_box.draw(screen, font_input)
        pass_box.draw(screen, font_input)
        if tab == 1:
            conf_box.draw(screen, font_input)

        # Action / switch buttons
        action_label = "Login" if tab == 0 else "Register"
        switch_label = "Register" if tab == 0 else "Login"
        _draw_button(screen, btn_action, action_label, font_label,
                     btn_action.collidepoint(mx, my))
        _draw_button(screen, btn_switch, switch_label, font_label,
                     btn_switch.collidepoint(mx, my))

        # Guest button
        guest_label = "Play as Guest (no save)"
        _draw_button(screen, btn_guest, guest_label, font_small,
                     btn_guest.collidepoint(mx, my))

        # Message
        if msg:
            color = TEXT_OK if msg_ok else TEXT_ERROR
            msg_lbl = font_small.render(msg, True, color)
            screen.blit(msg_lbl, msg_lbl.get_rect(centerx=sw // 2, y=py + PANEL_H + 14))

        if db is None:
            no_db = font_small.render("⚠  Database offline — scores won't be saved", True, TEXT_ERROR)
            screen.blit(no_db, no_db.get_rect(centerx=sw // 2, y=sh - 30))

        pygame.display.flip()
        dt = clock.tick(60) / 1000.0


def _handle_action(tab: int, db, username: str, password: str,
                   confirm: str) -> tuple[str, bool]:
    if db is None:
        return "No database connection.", False
    if not username.strip():
        return "Username cannot be empty.", False
    if not password:
        return "Password cannot be empty.", False

    if tab == 0:
        # Login
        user = db.login(username, password)
        if user:
            return f"Welcome back, {user.username}!", True
        return "Invalid username or password.", False
    else:
        # Register
        if password != confirm:
            return "Passwords do not match.", False
        try:
            db.register(username, password)
            return f"Account created! Logging in...", True
        except ValueError as e:
            return str(e), False
