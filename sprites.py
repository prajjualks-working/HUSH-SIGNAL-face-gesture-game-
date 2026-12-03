"""
sprites.py — textured, supersampled sprites: Astro-1 (Prajju's UFO),
Old Oru (a fierce Eurasian eagle-owl: mottled brown/tan/cream plumage,
cream facial disc, amber-orange eyes, dark hooked beak, feathery ear
tufts, glowing third-eye gem), asteroids, mines and debris, power-up
orbs, plus the small collectible drawings. To restyle any character,
edit its make_* here.
"""
import math
import random

import pygame

from config import CYAN, GOLD
from graphics import draw_glow, draw_text


# --------------------------------------------------------------------- UFO
def make_ufo_sprite():
    """Drawn large, scaled down in game, so edges stay smooth.
    Brushed-metal hull: horizontal grain streaks, panel seams, rivets
    with real highlight/shadow, scratches, and a glassy dome reflection."""
    surf = pygame.Surface((340, 190), pygame.SRCALPHA)
    dome = pygame.Rect(118, 8, 104, 74)
    # glass dome: deep base, sky reflection, diagonal window glare
    pygame.draw.ellipse(surf, (58, 168, 208), dome)
    pygame.draw.ellipse(surf, (140, 232, 248), (126, 13, 74, 40))
    pygame.draw.polygon(surf, (225, 252, 255), [(136, 62), (168, 12), (184, 12), (156, 62)])
    pygame.draw.ellipse(surf, (24, 92, 132), (146, 44, 52, 30))
    # Prajju the firefly in the dome: golden head, antennae, glow cheeks
    pygame.draw.circle(surf, (255, 205, 92), (170, 52), 16)
    pygame.draw.circle(surf, (255, 226, 140), (165, 46), 6)
    pygame.draw.circle(surf, (30, 24, 14), (164, 50), 3)
    pygame.draw.circle(surf, (30, 24, 14), (176, 50), 3)
    pygame.draw.arc(surf, (30, 24, 14), (162, 52, 16, 12), 0.3, 2.8, 2)
    pygame.draw.line(surf, (30, 24, 14), (162, 40), (152, 28), 2)
    pygame.draw.line(surf, (30, 24, 14), (178, 40), (188, 28), 2)
    pygame.draw.circle(surf, (255, 150, 120), (156, 58), 3)
    pygame.draw.circle(surf, (255, 150, 120), (184, 58), 3)
    pygame.draw.arc(surf, (235, 252, 255), dome.inflate(-8, -8), math.pi * 1.05, math.pi * 1.55, 4)
    # layered metallic hull
    pygame.draw.ellipse(surf, (16, 34, 40), (18, 66, 304, 62))
    pygame.draw.ellipse(surf, (56, 104, 110), (26, 60, 288, 56))
    pygame.draw.ellipse(surf, (118, 180, 182), (42, 58, 256, 42))
    pygame.draw.ellipse(surf, (214, 244, 240), (74, 60, 192, 26))
    pygame.draw.ellipse(surf, (22, 50, 58), (92, 96, 156, 30))
    pygame.draw.ellipse(surf, (16, 92, 104), (128, 100, 84, 20))  # tractor emitter
    # brushed-metal grain, clipped to the hull ellipse by equation
    rng = random.Random(1234)
    for _ in range(95):
        x = rng.uniform(34, 306)
        y = rng.uniform(62, 112)
        if ((x - 170) / 148) ** 2 + ((y - 88) / 27) ** 2 < 1:
            ln = rng.uniform(5, 22)
            col = rng.choice([(142, 196, 198), (84, 132, 138), (178, 220, 220), (64, 108, 116)])
            pygame.draw.line(surf, col, (x, y), (x + ln, y), 1)
    for _ in range(60):  # a whisper of pitting over the brushed grain
        x = rng.uniform(36, 304)
        y = rng.uniform(60, 114)
        if ((x - 170) / 148) ** 2 + ((y - 88) / 27) ** 2 < 1:
            pygame.draw.circle(surf, rng.choice([(160, 214, 212), (92, 140, 146), (196, 232, 228),
                                                 (72, 116, 124), (140, 190, 196)]),
                               (int(x), int(y)), 1)
    for _ in range(18):  # dust and star-sparkle settled on the dome glass
        x = rng.uniform(126, 214)
        y = rng.uniform(14, 76)
        if ((x - 170) / 52) ** 2 + ((y - 45) / 37) ** 2 < 1:
            pygame.draw.circle(surf, rng.choice([(235, 252, 255), (170, 230, 248), (120, 200, 235)]),
                               (int(x), int(y)), 1)
    # panel seams + rivets with highlight/shadow pairs
    for x in (92, 140, 200, 248):
        pygame.draw.line(surf, (38, 78, 84), (x, 66), (x - 6, 108), 2)
        pygame.draw.line(surf, (168, 214, 212), (x + 2, 66), (x - 4, 108), 1)
    for x in range(52, 292, 24):
        pygame.draw.circle(surf, (18, 44, 50), (x, 85), 3)
        pygame.draw.circle(surf, (190, 226, 224), (x - 1, 84), 1)
    # Astro-1's rescue livery: coral + gold cheat-lines sweeping the hull
    pygame.draw.arc(surf, (255, 122, 88), (44, 60, 252, 40), 0.35, 2.8, 4)
    pygame.draw.arc(surf, (255, 190, 92), (52, 64, 236, 36), 0.4, 2.75, 2)
    pygame.draw.arc(surf, (86, 240, 198), (60, 68, 220, 32), 0.45, 2.7, 1)
    # wear: scratches and a scorch kiss near the keel
    for (x, y, ln, ang) in ((70, 96, 16, 0.4), (238, 74, 12, -0.3), (120, 106, 9, 0.2)):
        pygame.draw.line(surf, (226, 240, 238), (x, y), (x + ln, y + ln * ang), 1)
    pygame.draw.ellipse(surf, (30, 30, 30), (150, 104, 44, 12))
    pygame.draw.ellipse(surf, (52, 46, 44), (156, 106, 32, 8))
    pygame.draw.arc(surf, (240, 255, 250), (30, 58, 280, 58), 0.25, 2.85, 3)
    pygame.draw.line(surf, (36, 84, 90), (52, 96), (288, 96), 2)
    pygame.draw.line(surf, (70, 120, 124), (104, 118), (88, 134), 5)
    pygame.draw.line(surf, (70, 120, 124), (236, 118), (252, 134), 5)
    pygame.draw.line(surf, (52, 96, 102), (76, 136), (140, 136), 5)
    pygame.draw.line(surf, (52, 96, 102), (200, 136), (264, 136), 5)
    return surf


# --------------------------------------------------------------------- Oru
# Logical size 320x280 (drawn at 2x). These landmarks line the dynamic
# eyes/gem up with the painted face, wherever the sprite is scaled to.
ORU_LOGICAL = (320, 280)
ORU_HEAD = (160, 92)
ORU_EYES = ((136, 94), (184, 94))
ORU_GEM = (160, 46)
ORU_TAUNTS = (
    "I SEE YOU, LITTLE LIGHT...",
    "MY HOLLOW. MY SIGNAL.",
    "THAT GLOW BETRAYS YOU!",
    "HUSH... OR BE FOUND!",
    "DEW BELONGS TO ORU!",
)


def make_oru_sprite():
    s = 2
    surf = pygame.Surface((320 * s, 280 * s), pygame.SRCALPHA)

    def R(x, y, w, h):
        return pygame.Rect(int(x * s), int(y * s), int(w * s), int(h * s))

    def P(points):
        return [(int(x * s), int(y * s)) for x, y in points]

    def C(color, center, r, width=0):
        pygame.draw.circle(surf, color, (int(center[0] * s), int(center[1] * s)), int(r * s), width * s if width else 0)

    def L(color, a, b, w=2):
        pygame.draw.line(surf, color, (a[0] * s, a[1] * s), (b[0] * s, b[1] * s), int(w * s))

    dark = (30, 22, 16)
    # --- flared wings built from individual flight feathers, each with a
    # shaft, barb streaks and a dark worn tip (eagle-owl browns)
    wing_tones = [(52, 38, 24), (72, 54, 32), (44, 32, 20), (88, 66, 38)]
    for side in (-1, 1):
        for f in range(6):
            base_x = 160 + side * (26 + f * 3)
            tip_x = 160 + side * (122 - f * 7)
            tip_y = 138 + f * 13
            feather = [(base_x, 112 + f * 4), (tip_x, tip_y),
                         (tip_x - side * 13, tip_y + 15), (base_x + side * 16, 142 + f * 5)]
            pygame.draw.polygon(surf, wing_tones[f % 4], P(feather))
            pygame.draw.line(surf, (16, 8, 26), ((base_x) * s, (118 + f * 4) * s),
                             ((tip_x - side * 5) * s, (tip_y + 7) * s), max(1, s))
            for b in range(4):  # barb streaks
                bx = base_x + (tip_x - base_x) * (0.25 + b * 0.17)
                by = (116 + f * 4) + (tip_y - 112) * (0.25 + b * 0.17)
                L((196, 164, 110), (bx, by), (bx - side * 7, by + 6), 1)
            pygame.draw.polygon(surf, (24, 17, 11),
                                P([(tip_x, tip_y), (tip_x - side * 13, tip_y + 15), (tip_x - side * 16, tip_y + 4)]))
        # moonlit rim along the wing shoulder
        pygame.draw.arc(surf, (206, 178, 128), R(160 + side * 20 - 46, 96, 92, 70), 0.2, 2.6, 2)
    # --- jagged tail
    for k in range(5):
        x = 132 + k * 14
        pygame.draw.polygon(surf, dark, P([(x, 226), (x + 8, 226), (x + 4, 246 - (k % 2) * 7)]))
    # --- body with mottled eagle-owl feather texture (dark brown base,
    # tan/cream barring — camouflage plumage, nothing cute about it)
    pygame.draw.ellipse(surf, dark, R(82, 104, 156, 138))
    pygame.draw.ellipse(surf, (58, 42, 26), R(98, 118, 124, 116))
    pygame.draw.ellipse(surf, (76, 56, 34), R(116, 136, 88, 92))
    rng = random.Random(99)
    feather_colors = [(104, 76, 44), (140, 108, 62), (66, 48, 28), (168, 134, 84), (92, 66, 38)]
    for row in range(7):
        y = 140 + row * 14
        for k in range(4 - (row % 2)):
            x = 160 + (k - 1.5 + (row % 2) * 0.5) * 30
            if ((x - 160) / 62) ** 2 + ((y - 182) / 66) ** 2 < 1:
                # soft shadow under each feather, the feather lip, then barbs
                pygame.draw.arc(surf, (14, 8, 24), R(x - 15, y - 4, 30, 15), 0.25, 2.9, 2)
                pygame.draw.arc(surf, feather_colors[(row + k) % 4],
                                R(x - 15, y - 7, 30, 15), 0.25, 2.9, 2)
                for b in range(3):
                    bx = x - 9 + b * 8
                    L(feather_colors[(row + k + 1) % 4], (bx, y - 5), (bx + 3, y + 3), 1)
                pygame.draw.arc(surf, (216, 188, 138), R(x - 15, y - 8, 30, 15), 3.4, 4.4, 1)
    for _ in range(230):  # dense speckled plumage, lit and shadow flecks
        x, y = rng.uniform(96, 224), rng.uniform(116, 232)
        if ((x - 160) / 74) ** 2 + ((y - 176) / 62) ** 2 < 1:
            pygame.draw.circle(surf, rng.choice(feather_colors + [(226, 204, 164), (38, 28, 18)]),
                               (int(x * s), int(y * s)), rng.randint(1, 2))
    # cool moonlight rim on the body's left edge, warm ember kiss on the right
    pygame.draw.arc(surf, (190, 170, 128), R(84, 106, 152, 134), 2.2, 3.6, 3)
    pygame.draw.arc(surf, (170, 84, 44), R(84, 106, 152, 134), 5.6, 6.1, 2)
    # --- head: fierce eagle-owl facial disc — cream/tan heart-shaped
    # disc ringed in near-black, dense brown mottling, NO smile anywhere
    C(dark, ORU_HEAD, 59)
    C((64, 46, 28), (160, 84), 50)
    pygame.draw.ellipse(surf, (26, 19, 13), R(114, 48, 92, 100))       # dark disc rim
    pygame.draw.ellipse(surf, (222, 196, 156), R(119, 52, 84, 92))     # cream disc
    pygame.draw.ellipse(surf, (236, 214, 176), R(129, 60, 64, 70))
    face_rng = random.Random(41)
    for _ in range(150):  # mottled barring across the disc
        x, y = face_rng.uniform(124, 196), face_rng.uniform(58, 138)
        if ((x - 160) / 40) ** 2 + ((y - 98) / 44) ** 2 < 1:
            pygame.draw.circle(surf, face_rng.choice([(196, 164, 116), (168, 132, 84),
                                                      (240, 226, 196), (120, 92, 58)]),
                               (int(x * s), int(y * s)), face_rng.randint(1, 2))
    L((150, 128, 104), (132, 66), (141, 82), 1)
    L((146, 60, 54), (128, 74), (140, 88), 2)      # the scar
    L((250, 240, 220), (131, 78), (139, 89), 1)
    # fierce V-brow: heavy dark ridge slanting down to the beak — the
    # permanent scowl of a Eurasian eagle-owl
    pygame.draw.polygon(surf, (24, 17, 11),
                        P([(122, 66), (160, 84), (198, 66), (192, 56), (160, 72), (128, 56)]))
    pygame.draw.arc(surf, (206, 178, 128), R(104, 36, 112, 112), 2.4, 3.4, 2)  # moon rim
    # prominent feathery ear tufts ("horns" of feathers, not devil horns):
    # dark fans with tan barb streaks and pale tips
    for side in (-1, 1):
        tuft = [(160 + side * 26, 58), (160 + side * 74, 2), (160 + side * 64, 60), (160 + side * 34, 68)]
        pygame.draw.polygon(surf, (34, 25, 16), P(tuft))
        pygame.draw.polygon(surf, (66, 48, 28),
                            P([(160 + side * 38, 46), (160 + side * 74, 2), (160 + side * 62, 50)]))
        for b in range(3):
            bx = 160 + side * (40 + b * 9)
            L((178, 144, 92), (bx, 52 - b * 6), (bx + side * 12, 22 - b * 4), 1)
        pygame.draw.polygon(surf, (232, 210, 170),
                            P([(160 + side * 64, 16), (160 + side * 74, 2), (160 + side * 68, 30)]))
    # forehead gem (third eye)
    gem = [(160, 30), (170, 46), (160, 62), (150, 46)]
    pygame.draw.polygon(surf, (196, 36, 52), P(gem))
    pygame.draw.polygon(surf, (255, 120, 100), P([(160, 36), (166, 46), (160, 56), (154, 46)]))
    # piercing amber-orange eyes ringed in black (pupils drawn live)
    for (ex, ey), side in zip(ORU_EYES, (-1, 1)):
        pygame.draw.polygon(surf, (24, 17, 11),
                            P([(ex - side * 19, ey - 20), (ex + side * 17, ey - 10),
                               (ex + side * 15, ey - 3), (ex - side * 17, ey - 12)]))
        C((12, 8, 6), (ex, ey), 14)
        C((255, 150, 40), (ex, ey), 12)
        C((214, 96, 22), (ex, ey), 8)
    # sharp, dark down-curved beak — a raptor's hook, no grin
    pygame.draw.polygon(surf, (44, 38, 34), P([(148, 106), (172, 106), (166, 124), (160, 138), (154, 124)]))
    pygame.draw.polygon(surf, (22, 19, 17), P([(155, 120), (165, 120), (160, 138)]))
    pygame.draw.line(surf, (96, 86, 78), (151, 109), (158, 121), 1)
    # --- perch branch: bark ridges, a knot, moss — then golden talons
    L((36, 24, 16), (22, 256), (298, 250), 7)
    L((52, 36, 22), (60, 253), (250, 248), 3)
    bark_rng = random.Random(8)
    for _ in range(36):
        bx = bark_rng.uniform(30, 290)
        by = 253.5 - (bx - 22) * (6 / 276) + bark_rng.uniform(-2.4, 2.4)
        L(bark_rng.choice([(24, 16, 10), (74, 54, 32), (46, 34, 20)]),
          (bx, by), (bx + bark_rng.uniform(5, 14), by + bark_rng.uniform(-1, 1)), 1)
    pygame.draw.circle(surf, (30, 20, 12), (int(238 * s), int(252 * s)), int(5 * s))
    pygame.draw.circle(surf, (66, 48, 28), (int(238 * s), int(252 * s)), int(3 * s))
    for mx in (70, 96, 258):
        pygame.draw.circle(surf, (52, 96, 52), (int(mx * s), int(250 * s)), int(3 * s))
    for dx in (-24, 0, 24):
        L((214, 172, 72), (160 + dx, 240), (154 + dx, 258), 3)
        pygame.draw.circle(surf, (214, 172, 72), (int((160 + dx) * s), int(240 * s)), int(3 * s))
    return surf


def draw_oru(surface, sprite, center, t, mood, player_pos, taunt=None):
    """Blit the painted Oru and animate eyes/gem/beak over it.
    mood: 0 idle, 1 warning, 2 strike."""
    bob = math.sin(t * 1.5) * 3
    rect = sprite.get_rect(center=(center[0], center[1] + bob))
    surface.blit(sprite, rect)
    factor = sprite.get_width() / ORU_LOGICAL[0]

    def at(logical):
        return (rect.left + logical[0] * factor, rect.top + logical[1] * factor)

    # forehead gem: always breathing with power, flaring before a strike
    if mood:
        draw_glow(surface, at(ORU_GEM), 34 * factor + 8, (255, 60, 40), 165)
    else:
        pulse = 0.5 + 0.5 * math.sin(t * 2.6)
        draw_glow(surface, at(ORU_GEM), (20 + 7 * pulse) * factor + 6, (255, 70, 60), int(60 + 60 * pulse))
    blink = (t % 3.9) < 0.11 and mood == 0
    for (lx, ly) in ORU_EYES:
        ex, ey = at((lx, ly))
        r = 13 * factor * (1.3 if mood == 2 else 1.12 if mood == 1 else 1.0)
        if mood:
            draw_glow(surface, (ex, ey), r * 3.0, (255, 70, 38), 170 if mood == 2 else 125)
        pygame.draw.circle(surface, (255, 158, 44) if mood == 0 else (255, 112, 30),
                           (int(ex), int(ey)), max(2, int(r)))
        pygame.draw.circle(surface, (160, 62, 14), (int(ex), int(ey)), max(2, int(r * 0.72)))
        tx = max(-1.0, min(1.0, (player_pos[0] - center[0]) / 340.0))
        ty = max(-1.0, min(1.0, (player_pos[1] - center[1]) / 340.0))
        px, py = ex + tx * r * 0.34, ey + ty * r * 0.3
        pygame.draw.circle(surface, (8, 2, 2), (int(px), int(py)), max(2, int(r * 0.4)))
        pygame.draw.circle(surface, (255, 238, 220), (int(px - r * 0.15), int(py - r * 0.17)),
                           max(1, int(r * 0.13)))
        if blink:
            pygame.draw.rect(surface, (222, 196, 156),
                             (ex - r, ey - r, r * 2, r * 1.6))
    if mood == 2:  # strike: beak thrown open, throat glowing
        bx, by = at((160, 128))
        draw_glow(surface, (bx, by), 30 * factor, (255, 56, 34), 130)
        pygame.draw.polygon(surface, (120, 16, 14),
                            [(bx - 8 * factor, by), (bx + 8 * factor, by), (bx, by + 13 * factor)])
    if taunt:
        draw_text(surface, taunt, (center[0], center[1] + sprite.get_height() // 2 + 18),
                  style="fantasy", size=22, color=(255, 120, 96), outline=2,
                  glow_color=(160, 24, 12))


# ------------------------------------------------------------------ hazards
def make_asteroid_sprite(radius, seed):
    rng = random.Random(seed)
    size = (radius + 6) * 4
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    cx = cy = size // 2
    pts = []
    for i in range(11):
        ang = i / 11 * math.tau
        r = (radius + 6) * rng.uniform(0.78, 1.16)
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    pygame.draw.polygon(surf, (104, 96, 84), pts)
    inner = [(cx + (x - cx) * 0.78, cy + (y - cy) * 0.78) for x, y in pts]
    pygame.draw.polygon(surf, (140, 128, 108), inner)
    pygame.draw.polygon(surf, (168, 156, 130), [(cx - (radius) * 0.55, cy - radius * 0.4),
                                                (cx + radius * 0.1, cy - radius * 0.75),
                                                (cx + radius * 0.28, cy - radius * 0.05),
                                                (cx - radius * 0.25, cy + radius * 0.18)])
    for _ in range(5):
        x = cx + rng.uniform(-radius * 0.55, radius * 0.55)
        y = cy + rng.uniform(-radius * 0.5, radius * 0.5)
        r = rng.uniform(radius * 0.16, radius * 0.3)
        pygame.draw.circle(surf, (96, 88, 76), (int(x), int(y)), int(r))
        pygame.draw.circle(surf, (128, 118, 100), (int(x + r * 0.14), int(y + r * 0.14)), int(r * 0.66))
        pygame.draw.circle(surf, (164, 154, 132), (int(x - r * 0.22), int(y - r * 0.22)), int(r * 0.4))
    # rocky finish: fracture cracks, stone speckle, mineral glints —
    # only where the rock actually is (alpha test keeps the silhouette clean)
    for _ in range(7):
        x = cx + rng.uniform(-radius * 0.6, radius * 0.6)
        y = cy + rng.uniform(-radius * 0.55, radius * 0.55)
        pts = [(x, y)]
        for _seg in range(3):
            x += rng.uniform(-radius * 0.28, radius * 0.28)
            y += rng.uniform(-radius * 0.24, radius * 0.24)
            pts.append((x, y))
        pygame.draw.lines(surf, (58, 50, 44), False, pts, 1)
    placed = 0
    guard = 0
    while placed < 120 and guard < 3000:
        guard += 1
        x, y = rng.uniform(4, size - 4), rng.uniform(4, size - 4)
        if surf.get_at((int(x), int(y))).a > 0:
            pygame.draw.circle(surf, rng.choice([(168, 158, 138), (92, 84, 74), (132, 122, 104)]),
                               (int(x), int(y)), rng.randint(1, 2))
            placed += 1
    for _ in range(4):  # embedded crystal glints catching the light
        x = cx + rng.uniform(-radius * 0.55, radius * 0.55)
        y = cy + rng.uniform(-radius * 0.5, radius * 0.5)
        if surf.get_at((int(x), int(y))).a > 0:
            col = rng.choice([(120, 235, 255), (255, 220, 130)])
            pygame.draw.line(surf, col, (x - 4, y), (x + 4, y), 1)
            pygame.draw.line(surf, col, (x, y - 4), (x, y + 4), 1)
    return surf


def make_mine_sprite():
    surf = pygame.Surface((120, 120), pygame.SRCALPHA)
    cx = cy = 60
    for i in range(8):
        ang = i / 8 * math.tau
        pygame.draw.line(surf, (148, 60, 60), (cx, cy),
                         (cx + math.cos(ang) * 52, cy + math.sin(ang) * 52), 7)
        pygame.draw.circle(surf, (198, 84, 84), (int(cx + math.cos(ang) * 52), int(cy + math.sin(ang) * 52)), 6)
    pygame.draw.circle(surf, (70, 26, 34), (cx, cy), 30)
    pygame.draw.circle(surf, (114, 40, 48), (cx, cy), 23)
    pygame.draw.arc(surf, (196, 120, 116), (cx - 23, cy - 23, 46, 46), 2.8, 5.6, 3)
    pygame.draw.arc(surf, (46, 16, 22), (cx - 23, cy - 23, 46, 46), 5.8, 2.4, 3)
    for i in range(6):  # casing bolts
        ang = i / 6 * math.tau
        bx, by = cx + math.cos(ang) * 17, cy + math.sin(ang) * 17
        pygame.draw.circle(surf, (52, 20, 26), (int(bx), int(by)), 3)
        pygame.draw.circle(surf, (170, 96, 96), (int(bx - 1), int(by - 1)), 1)
    pygame.draw.circle(surf, (198, 70, 70), (cx - 8, cy - 8), 8)
    pygame.draw.circle(surf, (255, 190, 170), (cx - 10, cy - 10), 3)
    return surf


def make_debris_sprite():
    surf = pygame.Surface((150, 110), pygame.SRCALPHA)
    pygame.draw.rect(surf, (96, 116, 128), (58, 34, 36, 42), border_radius=5)
    pygame.draw.rect(surf, (140, 168, 178), (64, 40, 24, 16))
    for px in (6, 98):
        pygame.draw.rect(surf, (42, 86, 158), (px, 26, 46, 52))
        for gx in range(px + 8, px + 46, 10):
            pygame.draw.line(surf, (110, 180, 230), (gx, 29), (gx, 75), 1)
        pygame.draw.line(surf, (110, 180, 230), (px + 3, 52), (px + 43, 52), 1)
    pygame.draw.line(surf, (170, 190, 198), (75, 34), (52, 8), 3)
    pygame.draw.circle(surf, (255, 110, 90), (50, 6), 5)
    return surf


# -------------------------------------------------------------- collectibles
def draw_crystal(surface, x, y, radius, t, seed):
    pulse = 1 + 0.1 * math.sin(t * 5 + seed)
    width = abs(math.cos(t * 2.4 + seed)) * 19 + 7
    bob_y = y + math.sin(t * 2.2 + seed) * 4
    r = radius * pulse
    draw_glow(surface, (x, bob_y), 52, CYAN, 145)
    pts = [(x, bob_y - r), (x + width, bob_y), (x, bob_y + r), (x - width, bob_y)]
    pygame.draw.polygon(surface, (52, 190, 220), pts)
    inner = [(x, bob_y - r * 0.58), (x + width * 0.55, bob_y),
             (x, bob_y + r * 0.58), (x - width * 0.55, bob_y)]
    pygame.draw.polygon(surface, (190, 249, 255), inner)
    # cut-gem facet lines so it reads as a crystal, not a flat diamond
    pygame.draw.line(surface, (255, 255, 255), (x, bob_y - r), (x, bob_y + r), 2)
    pygame.draw.line(surface, (120, 220, 245), (x - width, bob_y), (x + width, bob_y), 1)
    pygame.draw.line(surface, (235, 252, 255), (x, bob_y - r), (x + width * 0.55, bob_y), 1)
    pygame.draw.line(surface, (30, 130, 180), (x, bob_y + r), (x - width * 0.55, bob_y), 1)
    pygame.draw.circle(surface, (255, 255, 255),
                       (int(x - width * 0.3), int(bob_y - r * 0.34)), 2)
    # a tiny leaf: this dew grew in the Hollow
    pygame.draw.ellipse(surface, (74, 200, 110), (x - 3, bob_y - r - 9, 14, 7))


def draw_core(surface, x, y, t, seed):
    bob_y = y + math.sin(t * 2.6 + seed) * 6
    pulse = 1 + 0.14 * math.sin(t * 6 + seed)
    draw_glow(surface, (x, bob_y), 56 * pulse, GOLD, 165)
    pygame.draw.circle(surface, (255, 176, 62), (int(x), int(bob_y)), int(17 * pulse))
    pygame.draw.circle(surface, (255, 233, 160), (int(x), int(bob_y)), int(10 * pulse))
    bolt = [(x + 2, bob_y - 9), (x - 5, bob_y + 2), (x, bob_y + 2),
            (x - 2, bob_y + 10), (x + 6, bob_y - 2), (x + 1, bob_y - 2)]
    pygame.draw.polygon(surface, (196, 120, 16), bolt)
    pygame.draw.circle(surface, GOLD, (int(x), int(bob_y)), int(24 + 4 * math.sin(t * 6 + seed)), 2)


POWERUP_STYLE = {
    "shield": ((92, 235, 255), "SHIELD+"),
    "overload": ((216, 140, 255), "TRACTOR"),
    "chrono": ((130, 180, 255), "CHRONO"),
    "multi": ((255, 213, 92), "x2 SCORE"),
}


def draw_powerup(surface, x, y, subtype, t, seed, scale=1.0):
    """A glowing power-up orb: coloured core, rotating arc ring, glyph.
    Distinct silhouette from crystals (diamond) and cores (sun disc)."""
    color, _label = POWERUP_STYLE[subtype]
    bob_y = y + math.sin(t * 2.8 + seed) * 5
    pulse = 1 + 0.13 * math.sin(t * 6 + seed)
    r = 21 * pulse * scale
    draw_glow(surface, (x, bob_y), 58 * pulse, color, 170)
    pygame.draw.circle(surface, (10, 22, 34), (int(x), int(bob_y)), int(r))
    pygame.draw.circle(surface, color, (int(x), int(bob_y)), int(r), 3)
    for k in range(2):
        arc = pygame.Rect(x - r - 6, bob_y - r - 6, (r + 6) * 2, (r + 6) * 2)
        start = t * (2.4 if k == 0 else -1.7) + k * math.pi
        pygame.draw.arc(surface, color, arc, start, start + 1.5, 3)
    cx, cy = int(x), int(bob_y)
    if subtype == "shield":
        pygame.draw.polygon(surface, color, [(cx, cy - 10), (cx + 8, cy - 5), (cx + 8, cy + 3),
                                             (cx, cy + 11), (cx - 8, cy + 3), (cx - 8, cy - 5)], 2)
        pygame.draw.circle(surface, color, (cx, cy), 2)
    elif subtype == "overload":
        for dx in (-7, 0, 7):
            pygame.draw.line(surface, color, (cx + dx, cy - 9), (cx + dx, cy + 6), 2)
            pygame.draw.polygon(surface, color, [(cx + dx - 3, cy + 6), (cx + dx + 3, cy + 6), (cx + dx, cy + 11)])
    elif subtype == "chrono":
        pygame.draw.circle(surface, color, (cx, cy), 9, 2)
        pygame.draw.line(surface, color, (cx, cy), (cx, cy - 6), 2)
        pygame.draw.line(surface, color, (cx, cy), (cx + 5, cy + 2), 2)
    else:  # multi
        draw_text(surface, "x2", (cx, cy), style="arcade", size=13, color=color)


def draw_moth(surface, x, y, t, seed):
    flap = math.sin(t * 22 + seed) * 0.55
    for side in (-1, 1):
        w = 15 + flap * 7 * side
        pygame.draw.ellipse(surface, (198, 198, 210),
                            (x + (2 if side > 0 else -2 - abs(w)), y - 7, abs(w), 13))
    pygame.draw.ellipse(surface, (94, 90, 102), (x - 4, y - 6, 8, 13))
    draw_glow(surface, (x, y), 18, (200, 205, 225), 70)
