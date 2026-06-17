from __future__ import annotations
import pygame
import math


BIKE_FRAME      = (40,  130, 220) 
BIKE_WHEEL      = (30,   30,  30) 
BIKE_SPOKE      = (160, 160, 160)
BIKE_CHAIN      = (120, 120, 120)
RIDER_SKIN      = (255, 200, 140)
RIDER_SHIRT     = (220,  80,  40)  
RIDER_HELMET    = (255, 215,   0)   
BOX_COLOR       = (200,  60,  40)  
BOX_LID         = (230,  90,  60)

DOG_BODY        = (200, 140,  60)  
DOG_BELLY       = (230, 190, 130)
DOG_NOSE        = ( 60,  30,  20)
DOG_EYE_WHITE  = (255, 255, 255)
DOG_EYE_PUPIL  = ( 20,  20,  20)
DOG_CHASE_BODY  = (200,  50,  50)   
DOG_STUN        = (150, 150, 240)


def draw_bike(surface: pygame.Surface, sx: int, sy: int,
              angle_deg: float = 0.0,
              boosted: bool = False,
              shielded: bool = False,
              repelling: bool = False,
              flicker: bool = False) -> None:
 
    if flicker:
        return 

    flip = math.cos(math.radians(angle_deg)) < 0

    frame_col = BIKE_FRAME
    if boosted:
        frame_col = (255, 140,  20)
    elif shielded:
        frame_col = ( 80, 200, 255)
    elif repelling:
        frame_col = ( 80, 220, 120)

    def pt(dx, dy):
        x = sx + (-dx if flip else dx)
        return (x, sy + dy)

    WR = 13
    rear_cx,  rear_cy  = pt(-14,  8)
    front_cx, front_cy = pt( 14,  8)

    for cx, cy in [(rear_cx, rear_cy), (front_cx, front_cy)]:
        pygame.draw.circle(surface, BIKE_WHEEL,  (cx, cy), WR)
        pygame.draw.circle(surface, BIKE_SPOKE,  (cx, cy), WR - 3, 1)
      
        for a in range(0, 180, 45):
            rad = math.radians(a)
            ex  = int(cx + math.cos(rad) * (WR - 2))
            ey  = int(cy + math.sin(rad) * (WR - 2))
            pygame.draw.line(surface, BIKE_SPOKE, (cx, cy), (ex, ey), 1)

    bb  = pt(  0,  8) 
    ht  = pt( 13, -4) 
    hb  = pt( 13,  8) 
    st  = pt( -8, -6)  
    pygame.draw.line(surface, frame_col, bb,  ht,  3)
    pygame.draw.line(surface, frame_col, bb,  st,  3) 
    pygame.draw.line(surface, frame_col, st,  ht,  3)  
    pygame.draw.line(surface, frame_col, bb,  (rear_cx, rear_cy), 2)
    pygame.draw.line(surface, frame_col, ht,  (front_cx, front_cy), 2)

    # Chain ring
    pygame.draw.circle(surface, BIKE_CHAIN, bb, 5, 2)

    # Handlebar
    hbar_base = pt(12, -4)
    hbar_end  = pt(14, -9)
    pygame.draw.line(surface, frame_col, hbar_base, hbar_end, 3)

    # Saddle
    saddle_c = pt(-9, -7)
    saddle_l = pt(-14, -6)
    saddle_r = pt(-4,  -6)
    pygame.draw.line(surface, (80, 50, 30), saddle_l, saddle_r, 3)

    # ── Rider ────────────────────────────────────────────────────────
    # Torso (leaning forward)
    torso_bot = pt(-6,  -6)
    torso_top = pt(  5, -18)
    pygame.draw.line(surface, RIDER_SHIRT, torso_bot, torso_top, 5)

    # Head
    head = pt(7, -22)
    pygame.draw.circle(surface, RIDER_SKIN,   head, 6)
    pygame.draw.circle(surface, RIDER_HELMET, head, 6, 2)

    # Arms (reaching to handlebar)
    arm_s = pt( 5, -17)
    arm_e = pt(13, -10)
    pygame.draw.line(surface, RIDER_SKIN, arm_s, arm_e, 3)

    # Pizza box on back
    box_bl = pt(-16, -14)
    box_br = pt( -6, -14)
    box_tr = pt( -4, -22)
    box_tl = pt(-14, -22)
    pygame.draw.polygon(surface, BOX_COLOR,
                        [box_bl, box_br, box_tr, box_tl])
    pygame.draw.polygon(surface, BOX_LID,
                        [box_bl, box_br, box_tr, box_tl], 2)

    # Legs (pedalling — static simplified)
    leg_hip  = pt(-5, -6)
    leg_knee = pt(-3,  2)
    leg_foot = pt( 1,  8)
    pygame.draw.line(surface, (60, 40, 80), leg_hip,  leg_knee, 4)
    pygame.draw.line(surface, (60, 40, 80), leg_knee, leg_foot, 4)


# ── Dog ──────────────────────────────────────────────────────────────────────

def draw_dog(surface: pygame.Surface, sx: int, sy: int,
             chasing: bool = False,
             stunned: bool = False,
             facing_left: bool = False) -> None:
    
    from src.fonts import F

    if stunned:
        sprite = F.dog_stun
    elif chasing:
        sprite = F.dog_chase
    else:
        sprite = F.dog_normal

    w, h   = sprite.get_size()

    if facing_left:
        sprite = pygame.transform.flip(sprite, True, False)

    dest = sprite.get_rect(center=(sx, sy))
    surface.blit(sprite, dest)

    if chasing:
        pygame.draw.circle(surface, (220, 50, 50), (sx, sy), w // 2 + 3, 2)

    if stunned:
        t = pygame.time.get_ticks() / 300.0
        for i in range(3):
            a   = t + i * (2 * math.pi / 3)
            stx = sx + int(math.cos(a) * (w // 2 + 6))
            sty = sy - 4 + int(math.sin(a) * 5)
            pygame.draw.circle(surface, (255, 255, 0), (stx, sty), 3)
