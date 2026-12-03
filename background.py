"""
background.py — the living world: deep-space sky over a moonlit garden
over a scrolling retro vector grid. Every layer moves.
Star/nebula counts, planet, trees, grass etc. are all set in __init__ —
edit those lists to make the world busier or calmer.
"""
import math
import random

import pygame

from config import HEIGHT, LANES_Y, WIDTH
from graphics import draw_glow

HORIZON = 616


class AnimatedWorld:
    def __init__(self):
        rng = random.Random(20261016)
        self.layers = []
        for count, speed, size in ((90, 14, 1), (60, 32, 2), (34, 62, 3)):
            self.layers.append([{"x": rng.uniform(0, WIDTH), "y": rng.uniform(0, 600),
                                 "speed": speed, "size": size, "phase": rng.uniform(0, math.tau)}
                                for _ in range(count)])
        self.nebulae = [{"x": rng.uniform(0, WIDTH), "y": rng.uniform(50, 420),
                         "r": rng.uniform(110, 240), "speed": rng.uniform(4, 10),
                         "color": rng.choice([(26, 120, 84), (44, 90, 140), (94, 52, 130), (22, 140, 120)])}
                        for _ in range(8)]
        self.clouds = [(rng.uniform(0, WIDTH), rng.uniform(24, 130), rng.uniform(60, 130)) for _ in range(5)]
        self.grass = [(rng.uniform(8, WIDTH - 8), rng.uniform(15, 40), rng.uniform(0, math.tau))
                      for _ in range(105)]
        self.flowers = [(rng.uniform(16, WIDTH - 16), rng.uniform(HORIZON - 58, HORIZON - 8),
                         rng.uniform(0, math.tau),
                         rng.choice([(255, 170, 210), (170, 210, 255), (255, 230, 150)]))
                        for _ in range(32)]
        self.fireflies = [{"x": rng.uniform(0, WIDTH), "y": rng.uniform(180, 600),
                           "phase": rng.uniform(0, math.tau), "speed": rng.uniform(8, 22)}
                          for _ in range(15)]
        self.pollen = [(rng.uniform(0, WIDTH), rng.uniform(120, HORIZON),
                        rng.uniform(10, 26), rng.uniform(0, math.tau)) for _ in range(26)]
        self.trees_x = [52, 112, WIDTH - 58, WIDTH - 118]
        self.grid_phase = 0.0
        self.shoot = None
        self.shoot_timer = 5.0
        self.night = self._gradient((5, 18, 34), (6, 44, 25))
        self.dawn = self._gradient((58, 40, 52), (34, 58, 28))
        # ---- pre-rendered pieces (drawn every frame, built only once) ----
        self.cloud_surfaces = []
        for x, y, w in self.clouds:
            cloud = pygame.Surface((int(w * 2), 34), pygame.SRCALPHA)
            pygame.draw.ellipse(cloud, (14, 28, 38, 140), (0, 8, w, 22))
            pygame.draw.ellipse(cloud, (14, 28, 38, 140), (w * 0.4, 0, w * 0.9, 28))
            self.cloud_surfaces.append(cloud)
        self._planet_shadow = pygame.Surface((106, 106), pygame.SRCALPHA)
        pygame.draw.circle(self._planet_shadow, (6, 18, 28, 110), (34, 53), 52)
        self._moon_shadow = pygame.Surface((48, 48), pygame.SRCALPHA)
        pygame.draw.circle(self._moon_shadow, (120, 124, 110, 60), (10, 24), 23)
        self._canopies = {rad: self._make_canopy(rad) for rad in (40, 29, 31)}

    @staticmethod
    def _make_canopy(rad):
        """One leaf-cluster sprite: dark heart, clustered leaf texture,
        moonlit rim. Pre-rendered so the forest costs 3 blits per tree."""
        surf = pygame.Surface((rad * 2 + 4, rad * 2 + 4), pygame.SRCALPHA)
        c = rad + 2
        rng = random.Random(5 + rad)
        pygame.draw.circle(surf, (5, 22, 12), (c, c), rad)
        for _ in range(16):
            ang = rng.uniform(0, math.tau)
            rr = rng.uniform(0, rad * 0.82)
            pygame.draw.circle(surf, rng.choice([(8, 30, 16), (11, 38, 20), (6, 25, 13)]),
                               (int(c + math.cos(ang) * rr), int(c + math.sin(ang) * rr * 0.8)),
                               rng.randint(3, 6))
        pygame.draw.arc(surf, (44, 96, 62), (2, 2, rad * 2, rad * 2), 3.4, 5.2, 2)
        return surf

    @staticmethod
    def _gradient(top, bottom):
        surf = pygame.Surface((WIDTH, HORIZON))
        for y in range(HORIZON):
            f = y / max(HORIZON - 1, 1)
            color = tuple(int(top[i] + (bottom[i] - top[i]) * f) for i in range(3))
            pygame.draw.line(surf, color, (0, y), (WIDTH, y))
        return surf

    def update(self, dt, scroll_speed, t):
        for layer in self.layers:
            for star in layer:
                star["x"] -= (scroll_speed * 0.12 + star["speed"]) * dt
                if star["x"] < -4:
                    star["x"], star["y"] = WIDTH + 4, random.uniform(0, 600)
        for neb in self.nebulae:
            neb["x"] -= neb["speed"] * dt
            if neb["x"] < -neb["r"]:
                neb["x"], neb["y"] = WIDTH + neb["r"], random.uniform(50, 420)
        for f in self.fireflies:
            f["x"] += math.cos(t * 0.6 + f["phase"]) * f["speed"] * dt
            f["y"] += math.sin(t * 0.8 + f["phase"] * 2) * f["speed"] * 0.7 * dt
            f["x"] = min(max(f["x"], 6), WIDTH - 6)
            f["y"] = min(max(f["y"], 150), HORIZON - 8)
        moved = []
        for x, y, speed, phase in self.pollen:
            y += speed * dt
            x += math.sin(t * 1.3 + phase) * 12 * dt
            if y > HORIZON:
                y, x = 120, random.uniform(0, WIDTH)
            moved.append((x, y, speed, phase))
        self.pollen = moved
        self.grid_phase = (self.grid_phase + scroll_speed * dt / 46.0) % 1.0
        self.shoot_timer -= dt
        if self.shoot_timer <= 0 and self.shoot is None:
            self.shoot = [random.uniform(100, 520), random.uniform(36, 170), 0.8]
            self.shoot_timer = random.uniform(5, 11)
        if self.shoot:
            self.shoot[0] += 460 * dt
            self.shoot[1] += 165 * dt
            self.shoot[2] -= dt
            if self.shoot[2] <= 0:
                self.shoot = None

    def draw(self, surface, t, dawn_progress, scroll_speed):
        surface.blit(self.night, (0, 0))
        if dawn_progress > 0:
            self.dawn.set_alpha(int(115 * dawn_progress))
            surface.blit(self.dawn, (0, 0))
        for neb in self.nebulae:
            draw_glow(surface, (neb["x"], neb["y"]), neb["r"], neb["color"], 50)
        # ringed planet: banded gas texture, storm spot, terminator shadow
        px, py = 132 + math.sin(t * 0.05) * 12, 118 + math.cos(t * 0.04) * 7
        draw_glow(surface, (px, py), 104, (70, 120, 150), 85)
        pygame.draw.circle(surface, (62, 112, 128), (int(px), int(py)), 53)
        for band, (col, yy, hh) in enumerate((
                ((84, 138, 152), -34, 13), ((52, 98, 118), -18, 11),
                ((96, 152, 160), -4, 12), ((58, 104, 124), 10, 11), ((76, 128, 140), 24, 12))):
            pygame.draw.arc(surface, col, (px - 52, py + yy, 104, hh * 2), 0.15, 2.99, 6)
        pygame.draw.ellipse(surface, (170, 120, 96), (px + 8, py + 2, 24, 11))
        pygame.draw.ellipse(surface, (196, 148, 118), (px + 12, py + 4, 15, 7))
        surface.blit(self._planet_shadow, (px - 53, py - 53))
        pygame.draw.arc(surface, (150, 205, 205), (px - 53, py - 53, 106, 106), 3.6, 5.4, 3)
        pygame.draw.ellipse(surface, (112, 182, 186), (px - 84, py + 30, 168, 28), 3)
        pygame.draw.ellipse(surface, (70, 128, 140), (px - 74, py + 34, 148, 21), 2)
        # moon: cratered, with a soft terminator
        moon = (872, 108)
        draw_glow(surface, moon, 54 + 5 * math.sin(t * 1.1), (240, 240, 200), 130)
        pygame.draw.circle(surface, (242, 240, 214), moon, 24)
        for (dx, dy, r) in ((-8, -5, 5), (7, 6, 4), (2, -11, 3), (-3, 10, 3), (11, -3, 2)):
            pygame.draw.circle(surface, (222, 218, 190), (moon[0] + dx, moon[1] + dy), r)
            pygame.draw.arc(surface, (198, 194, 168), (moon[0] + dx - r, moon[1] + dy - r, r * 2, r * 2), 2.4, 4.6, 1)
        surface.blit(self._moon_shadow, (moon[0] - 24, moon[1] - 24))
        # twinkling stars (fade at dawn)
        for layer in self.layers:
            for star in layer:
                tw = (0.55 + 0.45 * math.sin(t * 2.4 + star["phase"])) * (1 - dawn_progress * 0.75)
                if tw <= 0.08:
                    continue
                col = tuple(int(c * tw) for c in (216, 255, 236))
                pygame.draw.circle(surface, col, (int(star["x"]), int(star["y"])), star["size"])
                if star["size"] == 3 and tw > 0.8:
                    pygame.draw.line(surface, col, (star["x"] - 6, star["y"]), (star["x"] + 6, star["y"]), 1)
                    pygame.draw.line(surface, col, (star["x"], star["y"] - 6), (star["x"], star["y"] + 6), 1)
        # drifting clouds (pre-rendered sprites)
        for i, (x, y, w) in enumerate(self.clouds):
            cx = ((x + t * (5 + i * 1.7)) % (WIDTH + 180)) - 90
            surface.blit(self.cloud_surfaces[i], (cx, y))
        if self.shoot:
            x, y, _ = self.shoot
            pygame.draw.line(surface, (240, 255, 246), (x, y), (x - 56, y - 20), 2)
            pygame.draw.circle(surface, (255, 255, 255), (int(x), int(y)), 2)
        # garden ridges: two hills rolling slowly beneath the lanes
        for color, base, amp, speed, phase in (
                ((9, 34, 30), HORIZON - 22, 17, 0.13, 0.0), ((6, 26, 20), HORIZON - 4, 21, 0.08, 2.0)):
            pts = [(0, HORIZON)]
            for step in range(0, WIDTH + 40, 40):
                pts.append((step, base + math.sin(t * speed + step * 0.011 + phase) * amp))
            pts.append((WIDTH, HORIZON))
            pygame.draw.polygon(surface, color, pts)
        # swaying trees: pre-rendered leaf-cluster canopies on drawn trunks
        for i, tx in enumerate(self.trees_x):
            sway = int(math.sin(t * 0.9 + i * 1.6) * 4)
            pygame.draw.line(surface, (4, 14, 9), (tx, HORIZON), (tx - 3, HORIZON - 92), 9)
            pygame.draw.line(surface, (4, 14, 9), (tx - 2, HORIZON - 78), (tx - 20, HORIZON - 106), 5)
            pygame.draw.line(surface, (4, 14, 9), (tx - 2, HORIZON - 84), (tx + 17, HORIZON - 112), 5)
            for dx, dy, rad in ((0, -166, 40), (-25, -138, 29), (25, -140, 31)):
                canopy = self._canopies[rad]
                surface.blit(canopy, (tx + dx + sway - rad - 2, HORIZON + dy - rad - 2))
        # glowing lane guides with scrolling dashes
        for lane_y in LANES_Y:
            dash = int((t * scroll_speed) % 64)
            for x in range(-64, WIDTH + 64, 64):
                pygame.draw.line(surface, (26, 128, 86), (x - dash, lane_y + 46),
                                 (x - dash + 34, lane_y + 46), 2)
            pygame.draw.line(surface, (16, 74, 50), (0, lane_y + 46), (WIDTH, lane_y + 46), 1)
        self._draw_grid(surface)
        # garden life in front: flowers, grass, fireflies, pollen
        for x, y, phase, color in self.flowers:
            pulse = 0.6 + 0.4 * math.sin(t * 2 + phase)
            pygame.draw.circle(surface, color, (int(x), int(y)), max(1, int(2.6 * pulse)))
        for x, h, phase in self.grass:
            tip_x = x + math.sin(t * 1.8 + phase) * 6
            tone = [(16, 74, 30), (22, 96, 38), (12, 56, 24), (30, 112, 46)][int(phase * 10) % 4]
            pygame.draw.line(surface, tone, (x, HORIZON), (tip_x, HORIZON - h), 2)
            pygame.draw.line(surface, (44, 140, 62), (x, HORIZON - h * 0.45),
                             (tip_x, HORIZON - h), 1)
            if int(phase * 10) % 5 == 0:  # the odd dew-lit blade tip
                pygame.draw.circle(surface, (150, 235, 200), (int(tip_x), int(HORIZON - h)), 1)
        for f in self.fireflies:
            blink = 0.5 + 0.5 * math.sin(t * 2.6 + f["phase"])
            if blink > 0.35:
                draw_glow(surface, (f["x"], f["y"]), 13, (190, 255, 150), int(115 * blink))
                pygame.draw.circle(surface, (230, 255, 190), (int(f["x"]), int(f["y"])), 2)
        for x, y, speed, phase in self.pollen:
            pygame.draw.circle(surface, (200, 220, 170), (int(x), int(y)), 1)

    def _draw_grid(self, surface):
        pygame.draw.rect(surface, (4, 34, 22), (0, HORIZON, WIDTH, HEIGHT - HORIZON))
        vp = WIDTH // 2
        for i in range(-9, 10):
            pygame.draw.line(surface, (18, 112, 68), (vp + i * 16, HORIZON), (vp + i * 148, HEIGHT), 2)
        for k in range(9):
            f = ((k + self.grid_phase) / 9.0) ** 2
            y = HORIZON + f * (HEIGHT - HORIZON)
            bright = int(52 + 120 * f)
            pygame.draw.line(surface, (12, bright, 58), (0, int(y)), (WIDTH, int(y)), 2 if f > 0.4 else 1)
        pygame.draw.line(surface, (28, 160, 105), (0, HORIZON), (WIDTH, HORIZON), 2)
