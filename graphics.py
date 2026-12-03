"""
graphics.py — fonts/text styles, glow sprites, particles, floating text.
To change the game's typography: drop a .ttf in assets/fonts/ and point a
style at it in STYLE_FILES below. Sizes are chosen at each draw_text call.
"""
import math
import os
import random

import pygame

_HERE = os.path.dirname(os.path.abspath(__file__))
_FONT_DIR = os.path.join(_HERE, "assets", "fonts")
STYLE_FILES = {
    "title": "Creepster-Regular.ttf",      # huge spooky display
    "fantasy": "PirataOne-Regular.ttf",    # headings, taunts, labels
    "arcade": "PressStart2P-Regular.ttf",  # HUD numbers, Press-Z prompts
}
_font_cache = {}
_glow_cache = {}
_scaled_glow_cache = {}
_text_cache = {}


def get_font(style, size):
    key = (style, size)
    if key not in _font_cache:
        font = None
        filename = STYLE_FILES.get(style)
        if filename:
            path = os.path.join(_FONT_DIR, filename)
            if os.path.exists(path):
                try:
                    font = pygame.font.Font(path, size)
                except Exception:
                    font = None
        if font is None:
            if style == "arcade":
                font = pygame.font.SysFont("consolas,menlo,dejavusansmono,monospace", size, bold=True)
            else:
                font = pygame.font.SysFont("arial,dejavusans,sans", size, bold=(style != "body"))
        _font_cache[key] = font
    return _font_cache[key]


def draw_text(surface, text, pos, style="body", size=24, color=(255, 255, 255),
              align="center", outline=0, alpha=255, letter_spacing=0,
              wave_amp=0.0, time=0.0, glow_color=None):
    if letter_spacing or wave_amp:
        chars = [get_font(style, size).render(c if c.strip() else " ", True, color) for c in text]
        total = sum(c.get_width() for c in chars) + letter_spacing * max(0, len(chars) - 1)
        height = max((c.get_height() for c in chars), default=size)
        x = pos[0] - total // 2 if align == "center" else pos[0]
        y = pos[1] - height // 2 if align == "center" else pos[1]
        for i, ch in enumerate(chars):
            dy = int(math.sin(time * 4.0 + i * 0.5) * wave_amp) if wave_amp else 0
            shadow = get_font(style, size).render(text[i] if text[i].strip() else " ", True, (2, 16, 10))
            shadow.set_alpha(min(alpha, 150))
            surface.blit(shadow, (x + 2, y + dy + 3))
            ch.set_alpha(alpha)
            surface.blit(ch, (x, y + dy))
            x += ch.get_width() + letter_spacing
        return
    # Render the styled text ONCE into a cached composite (halo + shadow +
    # outline + face), then a single blit per draw — the HUD draws ~15
    # strings a frame, so this is the difference between 50 and 60 FPS.
    key = (text, style, size, tuple(color), outline,
           tuple(glow_color) if glow_color else None, alpha)
    cached = _text_cache.get(key)
    if cached is None:
        if len(_text_cache) > 500:
            _text_cache.clear()
        face = get_font(style, size).render(text, True, color)
        pad = max(outline, 2) + 3
        comp = pygame.Surface((face.get_width() + pad * 2, face.get_height() + pad * 2),
                              pygame.SRCALPHA)
        if glow_color:
            halo = get_font(style, size).render(text, True, glow_color)
            halo.set_alpha(min(alpha, 80))
            for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
                comp.blit(halo, (pad + dx, pad + dy))
        shadow = get_font(style, size).render(text, True, (2, 16, 10))
        shadow.set_alpha(min(alpha, 150))
        comp.blit(shadow, (pad + 2, pad + 3))
        if outline:
            edge = get_font(style, size).render(text, True, (3, 24, 14))
            edge.set_alpha(alpha)
            for dx in range(-outline, outline + 1):
                for dy in range(-outline, outline + 1):
                    if dx or dy:
                        comp.blit(edge, (pad + dx, pad + dy))
        face.set_alpha(alpha)
        comp.blit(face, (pad, pad))
        cached = (comp, pad, face.get_size())
        _text_cache[key] = cached
    comp, pad, (tw, th) = cached
    rect = pygame.Rect(0, 0, tw, th)
    if align == "center":
        rect.center = pos
    elif align == "topleft":
        rect.topleft = pos
    elif align == "topright":
        rect.topright = pos
    elif align == "midleft":
        rect.midleft = pos
    elif align == "midright":
        rect.midright = pos
    surface.blit(comp, (rect.x - pad, rect.y - pad))


def glow_sprite(radius, color):
    radius = int(max(4, min(radius, 96)))
    key = (radius, tuple(color))
    if key not in _glow_cache:
        surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        for r in range(radius, 0, -2):
            a = int(74 * (1 - r / radius) ** 1.6) + 4
            pygame.draw.circle(surf, (*color, a), (radius, radius), r)
        _glow_cache[key] = surf
    return _glow_cache[key]


def draw_glow(surface, pos, radius, color, alpha=180):
    size = int(radius * 2)
    if size <= 2:
        return
    key = (size, tuple(color))
    scaled = _scaled_glow_cache.get(key)
    if scaled is None:
        if len(_scaled_glow_cache) > 600:
            _scaled_glow_cache.clear()
        scaled = pygame.transform.smoothscale(glow_sprite(64, color), (size, size))
        _scaled_glow_cache[key] = scaled
    scaled.set_alpha(alpha)
    surface.blit(scaled, scaled.get_rect(center=pos))


# ------------------------------------------------------- procedural texture
def speckle_inside(surface, rng, count, region_test, colors, rmin=1, rmax=2):
    """Scatter tiny texture marks, keeping only points region_test accepts.
    region_test(x, y) -> bool, in surface pixel coordinates."""
    placed = 0
    guard = count * 30
    w, h = surface.get_size()
    while placed < count and guard > 0:
        guard -= 1
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        if region_test(x, y):
            pygame.draw.circle(surface, rng.choice(colors), (int(x), int(y)), rng.randint(rmin, rmax))
            placed += 1


def make_vignette(width, height):
    """Soft cinematic edge-darkening, generated small and scaled up."""
    small_w, small_h = 160, 90
    small = pygame.Surface((small_w, small_h), pygame.SRCALPHA)
    for y in range(small_h):
        for x in range(small_w):
            dx = (x / small_w - 0.5) * 2
            dy = (y / small_h - 0.5) * 2
            d = max(0.0, (dx * dx + dy * dy) ** 0.5 - 0.62)
            a = int(min(96, d * d * 190))
            if a:
                small.set_at((x, y), (2, 6, 4, a))
    return pygame.transform.smoothscale(small, (width, height))


def make_grain(width, height, seed=7, alpha=10):
    """One subtle film-grain frame (cycle a few for a living texture)."""
    rng = random.Random(seed)
    small = pygame.Surface((320, 180), pygame.SRCALPHA)
    for _ in range(2600):
        v = rng.randint(0, 255)
        small.set_at((rng.randrange(320), rng.randrange(180)), (v, v, v, alpha))
    return pygame.transform.smoothscale(small, (width, height))


def make_soft_shadow(width, height, alpha=110):
    surf = pygame.Surface((width, height), pygame.SRCALPHA)
    for i in range(10, 0, -1):
        a = int(alpha * (1 - i / 11) ** 1.5) + 4
        pygame.draw.ellipse(surf, (0, 0, 0, a),
                            (width * (i / 22), height * (i / 22),
                             width * (1 - i / 11), height * (1 - i / 11)))
    return surf


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "size", "gravity", "glow")

    def __init__(self, x, y, vx, vy, life, color, size, gravity=0.0, glow=True):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life = self.max_life = life
        self.color, self.size, self.gravity, self.glow = color, size, gravity, glow


class ParticleSystem:
    def __init__(self):
        self.items = []
        self.rings = []  # [x, y, max_radius, life, max_life, color, width]

    def emit(self, pos, vel, color, life=0.6, size=2.6, gravity=0.0, glow=True):
        self.items.append(Particle(pos[0], pos[1], vel[0], vel[1], life, color, size, gravity, glow))

    def shockwave(self, pos, color, max_radius=90, life=0.45, width=3):
        self.rings.append([pos[0], pos[1], float(max_radius), life, life, color, width])

    def burst(self, pos, color, count=16, speed=200, life=0.7, size=3.2, gravity=60):
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            sp = random.uniform(speed * 0.25, speed)
            self.items.append(Particle(pos[0], pos[1], math.cos(ang) * sp, math.sin(ang) * sp,
                                       life * random.uniform(0.6, 1.25), color,
                                       size * random.uniform(0.6, 1.4), gravity))

    def trail(self, pos, color=(120, 255, 190)):
        self.items.append(Particle(pos[0], pos[1], random.uniform(-38, -14), random.uniform(-12, 12),
                                   random.uniform(0.3, 0.55), color, random.uniform(1.6, 3.2), -14))

    def sparkle(self, pos, color=(255, 240, 170)):
        self.items.append(Particle(pos[0] + random.uniform(-8, 8), pos[1] + random.uniform(-8, 8),
                                   random.uniform(-14, 14), random.uniform(-26, -8),
                                   random.uniform(0.35, 0.7), color, random.uniform(1.5, 3), -20))

    def update(self, dt):
        alive = []
        for p in self.items:
            p.life -= dt
            if p.life > 0:
                p.vy += p.gravity * dt
                p.x += p.vx * dt
                p.y += p.vy * dt
                alive.append(p)
        self.items = alive
        rings = []
        for ring in self.rings:
            ring[3] -= dt
            if ring[3] > 0:
                rings.append(ring)
        self.rings = rings

    def draw(self, surface):
        for x, y, max_r, life, max_life, color, width in self.rings:
            frac = 1.0 - max(life / max_life, 0.0)
            radius = max(2, int(max_r * frac))
            ring = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(ring, (*color, int(190 * (1 - frac))), (radius + 2, radius + 2), radius, width)
            surface.blit(ring, (x - radius - 2, y - radius - 2))
        for p in self.items:
            frac = max(p.life / p.max_life, 0.0)
            if p.glow:
                draw_glow(surface, (p.x, p.y), p.size * 4 * frac + 2, p.color, int(150 * frac))
            pygame.draw.circle(surface, p.color, (int(p.x), int(p.y)), max(1, int(p.size * frac)))


class FloatingText:
    __slots__ = ("x", "y", "text", "color", "life", "max_life", "size", "style")

    def __init__(self, pos, text, color=(255, 220, 120), size=26, style="fantasy"):
        self.x, self.y = pos
        self.text, self.color, self.size, self.style = text, color, size, style
        self.life = self.max_life = 1.05

    def update(self, dt):
        self.life -= dt
        self.y -= 44 * dt
        return self.life > 0

    def draw(self, surface):
        draw_text(surface, self.text, (self.x, self.y), style=self.style, size=self.size,
                  color=self.color, outline=1,
                  alpha=int(255 * max(self.life / self.max_life, 0.0)))
