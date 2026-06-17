from __future__ import annotations
import pygame


DOG_SPRITE_SIZE = 36

def _make_dog_surfaces(emoji_font: pygame.font.Font) -> dict:
    base = emoji_font.render("🐕", True, (255, 255, 255))
    base = pygame.transform.smoothscale(base, (DOG_SPRITE_SIZE, DOG_SPRITE_SIZE))

    def tint(surf: pygame.Surface, r: int, g: int, b: int, strength: float) -> pygame.Surface:
        out  = surf.copy().convert_alpha()
        over = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        over.fill((r, g, b, int(255 * strength)))
        # Only tint non-transparent pixels
        over.blit(surf, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        out.blit(over, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
        return out

    return {
        "normal": base,
        "chase":  tint(base, 200,  30,  30, 0.45),
        "stun":   tint(base,  80,  80, 220, 0.50),
    }


class _Fonts:
    _ready = False

    def _init(self):
        if self._ready:
            return
        self.small       = pygame.font.SysFont("monospace",       13)
        self.medium      = pygame.font.SysFont("monospace",       16)
        self.large       = pygame.font.SysFont("monospace",       22, bold=True)
        self.xlarge      = pygame.font.SysFont("monospace",       32, bold=True)
        self.huge        = pygame.font.SysFont("monospace",       52, bold=True)
        self.title       = pygame.font.SysFont("monospace",       64, bold=True)
        self.label       = pygame.font.SysFont("monospace",       15)
        self.num_small   = pygame.font.SysFont("monospace",       11, bold=True)
        self.emoji_sm    = pygame.font.SysFont("segoe ui emoji",  14)
        self.emoji_md    = pygame.font.SysFont("segoe ui emoji",  18)
        self.emoji_lg    = pygame.font.SysFont("segoe ui emoji",  28)
        self.emoji_xl    = pygame.font.SysFont("segoe ui emoji",  48)

        _dog_font        = pygame.font.SysFont("segoe ui emoji",  DOG_SPRITE_SIZE + 4)
        _dogs            = _make_dog_surfaces(_dog_font)
        self.dog_normal  = _dogs["normal"]
        self.dog_chase   = _dogs["chase"]
        self.dog_stun    = _dogs["stun"]

        self._ready = True

    def __getattr__(self, name):
        self._init()
        return object.__getattribute__(self, name)

F = _Fonts()