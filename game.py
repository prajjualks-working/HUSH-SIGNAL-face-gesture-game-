"""
game.py — HUSH SIGNAL game logic and drawing.

Fused design:
  Astro-Lander's auto-flight, crystals, hazards, shield + Hush Hollow's
  Old Oru gaze beams, glow-risk carrying, Lily Pad banking.
Flight is FREE-RANGE: held arrows/gestures steer continuously (state
polling), taps nudge; the 3 lanes survive as Oru's threat bands.
Plus: progressive hull damage, 4 power-ups, dynamic difficulty, music.
Z (one press) = Hush Tractor: dims your glow AND tractors collectibles /
clears small hazards. Space = pulse shield. Both also confirm menus.

To change how the game *plays*, edit config.py. To change how it *looks*,
edit sprites.py / background.py / graphics.py. This file is the rules.
"""
import json
import math
import os
import random

import pygame

from config import DANGER_RANGE, MENU_LOCK

import sprites
from audio import SoundBank
from background import AnimatedWorld
from config import *
from graphics import (FloatingText, ParticleSystem, draw_glow, draw_text,
                      make_grain, make_soft_shadow, make_vignette)

ORU_CENTER = (1112, 166)
ORU_TAUNTS = sprites.ORU_TAUNTS


def clamp(value, low, high):
    return max(low, min(high, value))


def lerp(a, b, t):
    return a + (b - a) * t


class Entity:
    __slots__ = ("kind", "lane", "x", "y", "radius", "angle", "spin", "sprite",
                 "clearable", "passed", "warned", "seed", "life", "retarget", "age",
                 "subtype")

    def __init__(self, kind, lane, x, y, radius):
        self.kind, self.lane = kind, lane
        self.x, self.y, self.radius = float(x), float(y), radius
        self.angle = random.uniform(0, math.tau)
        self.spin = random.uniform(-70, 70)
        self.sprite = None
        self.clearable = kind in ("asteroid_small", "mine")
        self.passed = False
        self.warned = False
        self.seed = random.randint(1, 99999)
        self.life = 10.0
        self.retarget = 0.0
        self.age = 0.0
        self.subtype = None   # power-ups: shield / overload / chrono / multi
        if kind in ("asteroid_big", "asteroid_small"):
            self.sprite = sprites.make_asteroid_sprite(radius + 6, self.seed)
        elif kind == "mine":
            self.sprite = sprites.make_mine_sprite()
        elif kind == "debris":
            self.sprite = sprites.make_debris_sprite()


class Game:
    def __init__(self, screen=None):
        self.screen = screen if screen is not None else pygame.display.set_mode((WIDTH, HEIGHT))
        self.world = pygame.Surface((WIDTH, HEIGHT))
        self.vignette = make_vignette(WIDTH, HEIGHT)
        self.grain_frames = [make_grain(WIDTH, HEIGHT, seed=11 + i * 17) for i in range(3)]
        self.finish_frames = []
        for grain in self.grain_frames:  # vignette+grain pre-composited: 1 blit
            frame = self.vignette.copy()
            frame.blit(grain, (0, 0))
            self.finish_frames.append(frame)
        self.shadow_sprite = make_soft_shadow(160, 44)
        self._panel_cache = {}
        self.fade_alpha = 190.0     # opening fade-in
        self.chroma = 0.0           # chromatic-aberration feedback timer
        self.chroma_color = (255, 70, 60)
        self.bg = AnimatedWorld()
        self.particles = ParticleSystem()
        self.audio = SoundBank()
        self.ufo_sprite = sprites.make_ufo_sprite()
        oru = sprites.make_oru_sprite()
        self.oru_sprite = pygame.transform.smoothscale(oru, (300, 263))
        self.oru_sprite_title = pygame.transform.smoothscale(oru, (368, 322))
        self.texts = []
        self.state = "title"
        self.time = 0.0
        self.high_score = self._load_score()
        self.save_enabled = True
        self._reset_run()

    # ------------------------------------------------------------ high score
    def _score_file(self):
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscore.json")

    def _load_score(self):
        try:
            with open(self._score_file(), "r", encoding="utf-8") as fh:
                return int(json.load(fh).get("high_score", 0))
        except Exception:
            return 0

    def _save_score(self):
        self.high_score = max(self.high_score, int(self.score))
        if not self.save_enabled:
            return
        try:
            with open(self._score_file(), "w", encoding="utf-8") as fh:
                json.dump({"high_score": self.high_score}, fh)
        except Exception:
            pass

    # -------------------------------------------------------------- lifecycle
    def _reset_run(self):
        self.score = 0.0
        self.distance_km = 0.0
        self.elapsed = 0.0
        self.lives = START_LIVES
        self.carried = 0
        self.banked_dew = 0
        self.signal_units = 0.0
        self.crystals = 0
        self.cores = 0
        self.cleared = 0
        self.near_misses = 0
        self.combo = 0
        self.max_combo = 0
        self.combo_timer = 0.0
        self.streak = 0
        self.best_streak = 0
        self.win = False
        self.outcome = ""
        self.lane, self.col = START_LANE, START_COL
        self.ufo = pygame.Vector2(COLUMNS_X[self.col], LANES_Y[self.lane])
        self.ufo_vel = pygame.Vector2(0, 0)
        self.held = set()            # arrows held right now (gesture polling)
        self.ufo_angle = 0.0
        self.ufo_destroyed = False
        self.entities = []
        self.texts = []
        self.hush_timer = 0.0
        self.hush_cooldown = 0.0
        self.shield_timer = 0.0
        self.shield_cooldown = 0.0
        self.invuln_timer = 0.0
        self.crystal_timer = 0.8
        self.core_timer = 5.0
        self.powerup_timer = 7.0
        self.overload_timer = 0.0    # Tractor Overload (vacuum) remaining
        self.chrono_timer = 0.0      # Chrono-Slow Field remaining
        self.mult_timer = 0.0        # Score x2 remaining
        self._smoke_timer = 0.0
        self.hazard_timer = 2.3
        self.bank_timer_spawn = BANK_FIRST_TIME
        self.bank_hold = 0.0
        self.moth_timer = 14.0
        self.moth = None
        self.dying = 0.0
        self.over_timer = 0.0
        self.shake = 0.0
        self.flash_alpha = 0
        self.flash_color = (255, 60, 40)
        self.banner = ""
        self.banner_timer = 0.0
        self._shower_announced = set()
        self._trail_timer = 0.0
        self._tractor_fx_timer = 0.0
        self._shield_fx_timer = 0.0
        self._ambient_timer = 0.0
        self.zaps = []
        # Old Oru attack state
        self.oru_phase = "idle"       # idle / warn / strike
        self.oru_timer = 8.5          # first attack is late: a calm opening
        self.oru_lane = 1
        self.oru_warn_duration = ORU_WARN_START
        self.oru_hit_done = True
        self.oru_taunt = ""
        self.oru_taunt_timer = 0.0
        self.title_orbit = 0.0

    def start_game(self):
        self._reset_run()
        self.state = "play"
        self.fade_alpha = 170.0
        self.audio.play("start")
        self.audio.start_music()
        self.banner, self.banner_timer = "DAWN IN 2:00 - BANK DEW, FEED THE SIGNAL", 2.8

    def finish(self, win):
        if self.state == "over":
            return
        self.win = win
        self.hush_timer = 0.0
        self.shield_timer = 0.0
        self.oru_phase = "idle"
        self.oru_taunt_timer = 0.0
        if not win:
            self.ufo_destroyed = True
            self.audio.play("death")
        else:
            pct = self.signal_percent()
            if pct >= 1.0:
                self.outcome = "SIGNAL RESTORED!"
            elif pct >= 0.5:
                self.outcome = "SIGNAL SAVED!"
            else:
                self.outcome = "DAWN ESCAPE!"
            self.audio.play("win")
        self.state = "over"
        self.over_timer = 0.0
        self.fade_alpha = 150.0
        self.audio.stop_music()
        self._save_score()

    def signal_percent(self):
        return clamp(self.signal_units / SIGNAL_TARGET, 0.0, 1.0)

    # ----------------------------------------------------------------- input
    def handle_action(self, action):
        if action is None:
            return
        # Menus answer to Z (open mouth) ONLY: a natural blink is Space and
        # must never start or skip a screen.
        if self.state == "title":
            if action == "z":
                self.start_game()
            return
        if self.state == "over":
            if self.over_timer >= MENU_LOCK and action == "z":
                self.start_game()
            return
        if self.state != "play" or self.dying > 0:
            return
        if action == "up":
            self.nudge(-1, 0)
        elif action == "down":
            self.nudge(1, 0)
        elif action == "left":
            self.nudge(0, -1)
        elif action == "right":
            self.nudge(0, 1)
        elif action == "z":
            self.activate_hush()
        elif action == "space":
            self.activate_shield()

    def set_focus(self, focused):
        """Window focus from main.py. Keys only reach a focused window, so an
        unfocused round pauses instead of letting Oru win unfairly."""
        self.focused = bool(focused)

    def set_held(self, actions):
        """Arrows held right now, polled via pygame.key.get_pressed() in
        controls.py. A held head gesture = a held key = smooth flight."""
        self.held = set(actions)

    def nudge(self, d_lane, d_col):
        """One tap/pulse: an instant velocity kick. Holding the gesture
        takes over smoothly from there (see the flight model in update)."""
        self.ufo_vel.x += d_col * TAP_IMPULSE
        self.ufo_vel.y += d_lane * TAP_IMPULSE
        self.audio.play("move", min_interval=0.08)
        return True

    def queue_step(self, d_lane, d_col):
        """Backwards-compatible alias: a step is now a flight nudge."""
        return self.nudge(d_lane, d_col)

    def activate_hush(self):
        """Z: dim (Oru-proof) + tractor beam, one press, timed."""
        if self.state != "play" or self.dying > 0:
            return False
        if self.hush_cooldown > 0:
            self.audio.play("denied", min_interval=0.3)
            return False
        if not self._hush_useful():          # accidental open-mouth press: free, ignored
            self.audio.play("denied", min_interval=1.5)
            return False
        self.hush_timer = HUSH_TIME
        self.hush_cooldown = HUSH_COOLDOWN
        self.audio.play("tractor")
        return True

    def activate_shield(self):
        if self.state != "play" or self.dying > 0:
            return False
        if self.shield_cooldown > 0:
            self.audio.play("denied", min_interval=0.3)
            return False
        if not self._threat_near():          # accidental blink: free, ignored
            self.audio.play("denied", min_interval=1.5)
            return False
        self.shield_timer = SHIELD_TIME
        self.shield_cooldown = SHIELD_COOLDOWN
        self.audio.play("shield")
        self.particles.burst(self.ufo, CYAN, count=16, speed=150, life=0.5, size=2.6)
        self.particles.shockwave(self.ufo, CYAN, max_radius=105, life=0.5, width=4)
        return True

    def _hush_useful(self):
        """Z only commits (and starts its cooldown) when it can help: Oru is
        looking, or something collectible/clearable is in tractor range."""
        if self.oru_phase in ("warn", "strike"):
            return True
        reach = self.tractor_range()
        for e in self.entities:
            if e.kind in ("crystal", "core", "power") or getattr(e, "clearable", False):
                if (pygame.Vector2(e.x, e.y) - self.ufo).length() < reach:
                    return True
        return False

    def _threat_near(self):
        """Space (shield) only commits when danger is real: Oru is looking or
        a hazard is close ahead. Natural blinks therefore waste nothing."""
        if self.oru_phase in ("warn", "strike"):
            return True
        for e in self.entities:
            if e.kind in ("asteroid_big", "asteroid_small", "mine", "debris"):
                if -60 < e.x - self.ufo.x < DANGER_RANGE and abs(e.y - self.ufo.y) < 150:
                    return True
        return False

    # ------------------------------------------------------------- power-ups
    def tractor_range(self):
        """Current tractor/vacuum reach: screen-wide under Overload."""
        return WIDTH * 1.6 if self.overload_timer > 0 else TRACTOR_RANGE

    def score_points(self, base):
        """Score Multiplier Core: item/bank points are doubled."""
        return base * MULTIPLIER_FACTOR if self.mult_timer > 0 else base

    def spawn_powerup(self):
        lane = random.randrange(len(LANES_Y))
        ent = Entity("power", lane, WIDTH + 70, LANES_Y[lane], 26)
        ent.subtype = random.choice(("shield", "overload", "chrono", "multi"))
        self.entities.append(ent)
        return ent

    def apply_powerup(self, subtype, pos=None):
        """Fly-into-it effects. All four are instant and gesture-friendly."""
        pos = pos or (self.ufo.x, self.ufo.y)
        color, label = sprites.POWERUP_STYLE[subtype]
        if subtype == "shield":       # Phase Shield Booster
            self.shield_timer = SHIELD_TIME
            self.shield_cooldown = 0.0
            self.particles.shockwave(self.ufo, color, max_radius=125, life=0.5, width=4)
        elif subtype == "overload":   # Tractor Overload
            self.overload_timer = OVERLOAD_TIME
        elif subtype == "chrono":     # Chrono-Slow Field
            self.chrono_timer = CHRONO_TIME
            self.flash_color = (120, 170, 255)
            self.flash_alpha = max(self.flash_alpha, 46)
        else:                         # Score Multiplier Core
            self.mult_timer = MULTIPLIER_TIME
        self.audio.play("powerup")
        self.particles.burst(pos, color, count=24, speed=225, life=0.7, size=3.4)
        self.particles.burst(pos, (255, 255, 255), count=9, speed=120, life=0.5, size=2.2)
        self.particles.shockwave(pos, color, max_radius=95, life=0.45, width=3)
        self.texts.append(FloatingText((pos[0], pos[1] - 42), label + "!", color, 26))
        return True

    # ---------------------------------------------------------------- spawns
    def difficulty(self):
        """0 at launch -> 1 at dawn, smoothstep-eased so the opening is
        calm and the pressure arrives gradually, never as a step change."""
        p = clamp(self.elapsed / ROUND_TIME, 0.0, 1.0)
        return p * p * (3.0 - 2.0 * p)

    def scroll_speed(self):
        return lerp(BASE_SCROLL, MAX_SCROLL, self.difficulty())

    def spawn_crystals(self):
        lane = random.randrange(len(LANES_Y))
        for i in range(CRYSTAL_CHAIN):
            self.entities.append(Entity("crystal", lane, WIDTH + 70 + i * 82, LANES_Y[lane], 25))

    def spawn_core(self):
        gap = random.choice((0, 1))
        y = (LANES_Y[gap] + LANES_Y[gap + 1]) // 2
        self.entities.append(Entity("core", None, WIDTH + 70, y, 22))

    def spawn_hazard(self):
        lane = random.randrange(len(LANES_Y))
        near_lanes = {e.lane for e in self.entities
                      if e.kind in ("asteroid_big", "asteroid_small", "mine", "debris")
                      and e.x > WIDTH - 240}
        if near_lanes | {lane} >= {0, 1, 2}:
            return False
        kind = random.choices(("asteroid_big", "asteroid_small", "mine", "debris"),
                              weights=(34, 28, 20, 18), k=1)[0]
        radius = {"asteroid_big": 38, "asteroid_small": 24, "mine": 26, "debris": 32}[kind]
        self.entities.append(Entity(kind, lane, WIDTH + 80, LANES_Y[lane], radius))
        return True

    def spawn_bank(self):
        lane = random.randrange(len(LANES_Y))
        self.entities.append(Entity("bank", lane, WIDTH + 130, LANES_Y[lane], 74))
        self.texts.append(FloatingText((WIDTH - 190, LANES_Y[lane] - 62),
                                       "LILY PAD INBOUND", (190, 245, 205), 22))

    def spawn_moth(self):
        lane = random.randrange(len(LANES_Y))
        self.moth = Entity("moth", lane, 905, LANES_Y[lane], 16)
        self.audio.play("moth")
        self.texts.append(FloatingText((905, LANES_Y[lane] - 34),
                                       "A MOTH! ORU IS DISTRACTED", (215, 218, 230), 21))

    # ------------------------------------------------------------- Oru logic
    def start_oru_attack(self, forced_lane=None):
        self.oru_warn_duration = max(
            ORU_WARN_MIN,
            lerp(ORU_WARN_START, ORU_WARN_MIN, self.difficulty()))
        if forced_lane is not None:
            self.oru_lane = forced_lane
        elif self.moth is not None and random.random() < 0.65:
            self.oru_lane = self.moth.lane
        else:
            glow_chance = clamp(0.55 + self.carried * 0.04, 0.55, 0.85)
            self.oru_lane = self.lane if random.random() < glow_chance else random.randrange(len(LANES_Y))
            if self.oru_lane == self.lane and self.carried >= 5:
                self.banner, self.banner_timer = "YOUR GLOW BETRAYS YOU!", 1.8
        self.oru_phase = "warn"
        self.oru_timer = self.oru_warn_duration
        self.oru_hit_done = False
        self.oru_taunt = random.choice(ORU_TAUNTS)
        self.oru_taunt_timer = 2.2
        self.audio.play("warn", min_interval=0.5)
        return True

    def _oru_strike(self):
        self.oru_hit_done = True
        self.audio.play("beam")
        self.chroma = max(self.chroma, 0.24)
        self.chroma_color = (255, 90, 70)
        self.flash_color = (190, 220, 255)
        self.flash_alpha = max(self.flash_alpha, 52)
        lane_y = LANES_Y[self.oru_lane]
        # the moth decoy takes the gaze
        if self.moth is not None and abs(self.moth.y - lane_y) < ORU_BEAM_HEIGHT / 2 + 12:
            self.particles.burst((self.moth.x, self.moth.y), (215, 218, 230),
                                 count=18, speed=170, life=0.6, size=3)
            self.texts.append(FloatingText((self.moth.x, self.moth.y - 30),
                                           "THE MOTH TOOK THE GAZE!", (215, 218, 230), 21))
            self.moth = None
            self.moth_timer = random.uniform(*MOTH_INTERVAL)
        if abs(self.ufo.y - lane_y) >= ORU_BEAM_HEIGHT / 2 + 12 or self.invuln_timer > 0:
            return
        if self.hush_timer > 0:
            self.texts.append(FloatingText(self.ufo + pygame.Vector2(0, -58),
                                           "HIDDEN IN THE HUSH!", CYAN, 26))
            self.particles.burst(self.ufo, CYAN, count=10, speed=110, life=0.45, size=2.4)
            return
        self.apply_damage(source="beam")

    # ---------------------------------------------------------------- combat
    def explode_hazard(self, ent, award, color=(255, 170, 90)):
        self.particles.burst((ent.x, ent.y), color, count=24, speed=250, life=0.75, size=3.5)
        self.particles.burst((ent.x, ent.y), (255, 240, 190), count=11, speed=155, life=0.55, size=2.5)
        if award:
            award = self.score_points(award)
            self.score += award
            self.cleared += 1
            self.texts.append(FloatingText((ent.x, ent.y - 30), "+%d CLEARED" % award, CYAN, 22))

    def apply_damage(self, ent=None, source="hazard"):
        if self.state != "play" or self.dying > 0 or self.invuln_timer > 0:
            return False
        if self.shield_timer > 0:
            self.shield_timer = 0.0
            self.shake = 0.35
            self.chroma = 0.22
            self.chroma_color = (90, 220, 255)
            self.particles.shockwave(self.ufo, CYAN, max_radius=125, life=0.45, width=4)
            self.audio.play("shield_hit")
            if ent is not None:
                self.explode_hazard(ent, CLEAR_POINTS, color=CYAN)
            self.particles.burst(self.ufo, CYAN, count=22, speed=230, life=0.6, size=3.2)
            self.texts.append(FloatingText(self.ufo + pygame.Vector2(0, -60), "SHIELD SAVE!", CYAN, 27))
            return True
        lost = self.carried
        self.carried = 0
        self.streak = 0
        self.lives -= 1
        self.shake = 0.55
        self.chroma = 0.38
        self.chroma_color = (255, 70, 60)
        self.flash_color = (255, 48, 34)
        self.flash_alpha = 155
        self.particles.burst(self.ufo, (255, 120, 70), count=30, speed=255, life=0.8, size=3.8)
        self.particles.burst(self.ufo, GOLD, count=16, speed=175, life=0.65, size=2.8)
        if ent is not None and ent in self.entities:
            self.entities.remove(ent)
        if self.lives <= 0:
            self.dying = 1.25
            self.audio.play("explosion")
            self.particles.burst(self.ufo, (255, 90, 60), count=52, speed=330, life=1.1, size=4.6)
        else:
            self.audio.play("hit")
            self.invuln_timer = 2.5
            label = "GAZE CAUGHT YOU!" if source == "beam" else "HULL HIT!"
            self.texts.append(FloatingText(self.ufo + pygame.Vector2(0, -56), label, (255, 132, 108), 28))
            if lost:
                self.texts.append(FloatingText(self.ufo + pygame.Vector2(0, -30),
                                               "LOST %d DEW" % lost, GOLD, 21))
        return True

    def bank(self):
        count = self.carried
        if count <= 0:
            return 0
        multiplier = 1.0 + BANK_MULTIPLIER_STEP * (count - 1)
        points = self.score_points(int(round(count * BANK_POINTS_PER_DEW * multiplier)))
        self.streak += 1
        self.best_streak = max(self.best_streak, self.streak)
        if self.streak > 1:
            points += (self.streak - 1) * 15
        self.score += points
        self.banked_dew += count
        self.signal_units += count
        self.carried = 0
        self.bank_hold = 0.0
        self.audio.play("bank")
        bank_ent = next((e for e in self.entities if e.kind == "bank"), None)
        pos = (bank_ent.x, bank_ent.y) if bank_ent else (self.ufo.x, self.ufo.y)
        self.particles.burst(pos, GOLD, count=26, speed=210, life=0.85, size=3.4)
        self.particles.burst(pos, DEW, count=14, speed=145, life=0.7, size=2.8)
        self.particles.burst(pos, (255, 244, 190), count=10, speed=90, life=1.0, size=2.4, gravity=-60)
        self.particles.shockwave(pos, GOLD, max_radius=135, life=0.55, width=4)
        self.particles.shockwave(pos, CYAN, max_radius=88, life=0.4, width=3)
        label = "BANKED +%d" % points
        if self.streak > 1:
            label += "  STREAK x%d" % self.streak
        self.texts.append(FloatingText((pos[0], pos[1] - 56), label, GOLD, 29))
        return points

    # ---------------------------------------------------------------- update
    def update(self, dt):
        dt = min(max(dt, 0.0), 0.05)
        self.time += dt
        speed = self.scroll_speed() if self.state == "play" else 90
        if self.state == "play" and self.chrono_timer > 0:
            speed *= CHRONO_FACTOR   # Chrono-Slow: the world holds its breath
        self.bg.update(dt, speed, self.time)
        self.particles.update(dt)
        self.texts = [t for t in self.texts if t.update(dt)]
        self.zaps = [(pts, life - dt) for pts, life in self.zaps if life - dt > 0]
        if self.shake > 0:
            self.shake -= dt
        if self.flash_alpha > 0:
            self.flash_alpha = max(0, self.flash_alpha - int(400 * dt))
        if self.fade_alpha > 0:
            self.fade_alpha = max(0.0, self.fade_alpha - 460 * dt)
        if self.chroma > 0:
            self.chroma = max(0.0, self.chroma - dt)
        if self.banner_timer > 0:
            self.banner_timer -= dt
        if self.oru_taunt_timer > 0:
            self.oru_taunt_timer -= dt

        if self.state == "title":
            self.title_orbit += dt
            if random.random() < dt * 8:
                pos = (360 + math.cos(self.title_orbit * 0.8) * 120,
                       330 + math.sin(self.title_orbit * 1.2) * 26)
                self.particles.trail(pos)
            return
        if self.state == "over":
            self.over_timer += dt
            return

        if not getattr(self, "focused", True):
            return                      # window unfocused: pause the round
        if self.dying > 0:
            self.dying -= dt
            self.ufo.y += 125 * dt
            self.ufo_angle += 250 * dt
            if random.random() < dt * 22:
                self.particles.burst(self.ufo, (255, 140, 70), count=3, speed=115, life=0.5, size=3)
            if self.dying <= 0:
                self.finish(win=False)
            return

        self.elapsed += dt
        self.distance_km += speed * dt * 0.011
        self.score += speed * dt * 0.04
        if self.elapsed >= ROUND_TIME:
            self.finish(win=True)
            return
        for mark, label in ((40, "ASTEROID SHOWER INBOUND"), (85, "FINAL SHOWER - HOLD ON")):
            if self.elapsed >= mark and mark not in self._shower_announced:
                self._shower_announced.add(mark)
                self.banner, self.banner_timer = label, 2.6
                self.audio.play("warn")
        progress = self.difficulty()
        in_shower = (40 <= self.elapsed <= 48) or (85 <= self.elapsed <= 95)

        # timers
        for attr in ("hush_cooldown", "shield_cooldown", "invuln_timer", "combo_timer",
                     "overload_timer", "chrono_timer", "mult_timer"):
            if getattr(self, attr) > 0:
                setattr(self, attr, getattr(self, attr) - dt)
        if self.hush_timer > 0:
            self.hush_timer -= dt
        if self.shield_timer > 0:
            self.shield_timer -= dt
        if self.combo_timer <= 0:
            self.combo = 0

        # FREE-RANGE FLIGHT: held gestures steer continuously (state
        # polling), taps add a velocity kick, and exponential smoothing
        # turns both into analog-feeling motion. No lane snapping — the
        # lanes remain as Oru's threat bands. Position is clamped to a
        # generous safe rectangle; lane/column track the nearest band
        # for gaze targeting, warnings and spawn logic.
        target_vel = pygame.Vector2(
            (FREE_SPEED if "right" in self.held else 0) - (FREE_SPEED if "left" in self.held else 0),
            (FREE_SPEED if "down" in self.held else 0) - (FREE_SPEED if "up" in self.held else 0))
        blend = 1.0 - math.exp(-9.5 * dt)
        self.ufo_vel += (target_vel - self.ufo_vel) * blend
        if target_vel.length() == 0 and self.ufo_vel.length() < 4:
            self.ufo_vel = pygame.Vector2(0, 0)
        self.ufo += self.ufo_vel * dt
        min_x, max_x, min_y, max_y = UFO_BOUNDS
        self.ufo.x = clamp(self.ufo.x, min_x, max_x)
        self.ufo.y = clamp(self.ufo.y, min_y, max_y)
        if self.ufo.x in (min_x, max_x):
            self.ufo_vel.x = 0
        if self.ufo.y in (min_y, max_y):
            self.ufo_vel.y = 0
        self.lane = min(range(len(LANES_Y)), key=lambda i: abs(LANES_Y[i] - self.ufo.y))
        self.col = min(range(len(COLUMNS_X)), key=lambda i: abs(COLUMNS_X[i] - self.ufo.x))
        goal_bank = clamp(self.ufo_vel.y * 0.05, -19, 19)
        self.ufo_angle += (goal_bank - self.ufo_angle) * (1.0 - math.exp(-8.0 * dt))

        # progressive battle damage: 2 lives smokes, 1 life pours + sparks
        if self.lives == 2:
            self._smoke_timer -= dt
            if self._smoke_timer <= 0:
                self._smoke_timer = 0.13
                self.particles.emit(self.ufo + pygame.Vector2(-38, -14),
                                    (random.uniform(-16, -4), random.uniform(-34, -20)),
                                    (128, 128, 128), life=0.8, size=3.4, glow=False)
        elif self.lives == 1:
            self._smoke_timer -= dt
            if self._smoke_timer <= 0:
                self._smoke_timer = 0.05
                self.particles.emit(self.ufo + pygame.Vector2(random.uniform(-40, 30), -12),
                                    (random.uniform(-20, 0), random.uniform(-44, -24)),
                                    random.choice(((104, 104, 104), (150, 150, 150))),
                                    life=0.9, size=4.2, glow=False)
                if random.random() < 0.35:
                    self.particles.emit(self.ufo + pygame.Vector2(random.uniform(-30, 40), 6),
                                        (random.uniform(-70, 70), random.uniform(-60, 30)),
                                        random.choice(((255, 176, 84), (255, 120, 60))),
                                        life=0.32, size=2.2)
        self._trail_timer -= dt
        if self._trail_timer <= 0:
            self._trail_timer = 0.03
            color = (120, 200, 255) if self.hush_timer > 0 else (120, 255, 190)
            self.particles.trail((self.ufo.x - 74, self.ufo.y + 16 + random.uniform(-3, 3)), color)

        # living-FX emitters: tractor stream, shield shimmer, ambient motes
        if self.hush_timer > 0:
            self._tractor_fx_timer -= dt
            if self._tractor_fx_timer <= 0:
                self._tractor_fx_timer = 0.045
                ang = random.uniform(-0.5, 0.5)
                spd = random.uniform(120, 210)
                self.particles.emit(
                    (self.ufo.x + 54 + math.cos(ang) * 8, self.ufo.y + 16 + math.sin(ang) * 8),
                    (math.cos(ang) * spd, math.sin(ang) * spd + 18),
                    random.choice((CYAN, (140, 240, 255), (120, 255, 190))),
                    life=0.55, size=random.uniform(1.8, 3.0))
        if self.shield_timer > 0:
            self._shield_fx_timer -= dt
            if self._shield_fx_timer <= 0:
                self._shield_fx_timer = 0.09
                ang = random.uniform(0, math.tau)
                self.particles.emit(
                    (self.ufo.x + math.cos(ang) * 92, self.ufo.y + math.sin(ang) * 72),
                    (math.cos(ang) * 24, math.sin(ang) * 24),
                    CYAN, life=0.4, size=2.4)
        self._ambient_timer -= dt
        if self._ambient_timer <= 0:
            self._ambient_timer = 0.5
            self.particles.emit(
                (random.uniform(0, WIDTH), random.uniform(120, HEIGHT)),
                (random.uniform(-9, 9), random.uniform(-14, -5)),
                random.choice((GOLD, (150, 255, 205), (190, 220, 255))),
                life=random.uniform(1.0, 1.8), size=random.uniform(1.2, 2.0))

        # Oru attack cycle
        if self.oru_phase == "idle":
            self.oru_timer -= dt
            if self.oru_timer <= 0:
                self.start_oru_attack()
        elif self.oru_phase == "warn":
            self.oru_timer -= dt
            if self.oru_timer <= 0:
                self.oru_phase = "strike"
                self.oru_timer = 0.42
                self._oru_strike()
                if self.state != "play":
                    return
        elif self.oru_phase == "strike":
            self.oru_timer -= dt
            if self.oru_timer <= 0:
                self.oru_phase = "idle"
                self.oru_timer = lerp(ORU_INTERVAL_START, ORU_INTERVAL_END, progress) * random.uniform(0.85, 1.15)

        # moth decoy movement
        if self.moth is not None:
            moth = self.moth
            moth.life -= dt
            moth.retarget -= dt
            if moth.retarget <= 0:
                moth.retarget = 2.6
                moth.lane = random.randrange(len(LANES_Y))
            moth.x = 905 + math.sin(self.time * 0.6 + moth.seed) * 150
            moth.y += (LANES_Y[moth.lane] - moth.y) * min(1.0, dt * 1.6)
            if moth.life <= 0:
                self.moth = None
                self.moth_timer = random.uniform(*MOTH_INTERVAL)
        else:
            self.moth_timer -= dt
            if self.moth_timer <= 0:
                self.spawn_moth()

        # spawns
        opening = self.elapsed < OPENING_CALM_SECONDS
        self.crystal_timer -= dt
        if self.crystal_timer <= 0:
            self.crystal_timer = random.uniform(1.2, 1.85) - progress * 0.35
            self.spawn_crystals()
        self.core_timer -= dt
        if self.core_timer <= 0:
            self.core_timer = random.uniform(*CORE_INTERVAL)
            self.spawn_core()
        self.powerup_timer -= dt
        if self.powerup_timer <= 0:
            self.powerup_timer = random.uniform(*POWERUP_INTERVAL)
            self.spawn_powerup()
        self.hazard_timer -= dt
        if self.hazard_timer <= 0:
            interval = lerp(HAZARD_INTERVAL_START, HAZARD_INTERVAL_END, progress)
            if opening:
                interval *= 1.45
            self.hazard_timer = interval * (0.62 if in_shower else 1.0) * random.uniform(0.85, 1.1)
            self.spawn_hazard()
        self.bank_timer_spawn -= dt
        if self.bank_timer_spawn <= 0:
            self.bank_timer_spawn = random.uniform(*BANK_INTERVAL)
            self.spawn_bank()

        self._update_entities(dt, speed)

    def _update_entities(self, dt, speed):
        hush_on = self.hush_timer > 0
        vacuum_on = hush_on or self.overload_timer > 0
        alive = []
        bank_contact = False
        for ent in self.entities:
            ent.age += dt
            ent.angle += ent.spin * dt
            ent.x -= speed * dt
            if vacuum_on:
                to_ufo = pygame.Vector2(self.ufo.x - ent.x, self.ufo.y - ent.y)
                dist = to_ufo.length()
                if ent.kind in ("crystal", "core") and dist < self.tractor_range():
                    if dist > 1:
                        pull = to_ufo.normalize() * (680 if self.overload_timer > 0 else 570) * dt
                        ent.x += pull.x
                        ent.y += pull.y
                elif hush_on and ent.clearable and dist < TRACTOR_RANGE:
                    self.explode_hazard(ent, CLEAR_POINTS)
                    self.audio.play("clear", min_interval=0.1)
                    self.zaps.append(([(self.ufo.x + 52, self.ufo.y + 14),
                                        ((self.ufo.x + ent.x) / 2 + random.uniform(-13, 13),
                                         (self.ufo.y + ent.y) / 2 + random.uniform(-13, 13)),
                                        (ent.x, ent.y)], 0.16))
                    continue
            if ent.x < -150:
                continue
            if ent.kind == "bank":
                on_pad = (((self.ufo.x - ent.x) / 108.0) ** 2 + ((self.ufo.y - ent.y) / 54.0) ** 2) <= 1.0
                if on_pad and self.carried > 0:
                    bank_contact = True
                alive.append(ent)
                continue
            if ent.kind not in ("crystal", "core", "power") and not ent.warned \
                    and ent.lane == self.lane and 0 < ent.x - self.ufo.x < 760:
                ent.warned = True
                self.audio.play("warn", min_interval=0.5)
            if ent.kind not in ("crystal", "core", "bank", "power") and not ent.passed \
                    and ent.x + ent.radius < self.ufo.x - 30:
                ent.passed = True
                if abs(ent.y - self.ufo.y) < 118:
                    self.near_misses += 1
                    award = self.score_points(NEAR_MISS_POINTS)
                    self.score += award
                    self.audio.play("nearmiss", min_interval=0.2)
                    self.texts.append(FloatingText((self.ufo.x + 16, self.ufo.y - 56),
                                                   "NEAR MISS +%d" % award, (170, 255, 220), 20))
            dist = math.hypot(ent.x - self.ufo.x, ent.y - self.ufo.y)
            if ent.kind == "power" and dist < 60:   # generous gesture hitbox
                self.apply_powerup(ent.subtype, (ent.x, ent.y))
                continue
            if ent.kind == "crystal" and dist < 54:
                if self.carried < MAX_CARRIED:
                    self.carried += 1
                    self.crystals += 1
                    self.combo += 1
                    self.max_combo = max(self.max_combo, self.combo)
                    self.combo_timer = 4.0
                    self.score += self.score_points(CRYSTAL_TOUCH_POINTS)
                    self.audio.play("collect", min_interval=0.04)
                    self.particles.burst((ent.x, ent.y), CYAN, count=12, speed=160, life=0.5, size=2.8)
                else:
                    self.audio.play("denied", min_interval=0.6)
                    self.texts.append(FloatingText(self.ufo + pygame.Vector2(0, -52),
                                                   "FULL! FIND A LILY PAD", GOLD, 21))
                    alive.append(ent)
                continue
            if ent.kind == "core" and dist < 52:
                award = self.score_points(CORE_POINTS)
                self.score += award
                self.cores += 1
                self.signal_units += 1.0
                self.audio.play("core")
                self.particles.burst((ent.x, ent.y), GOLD, count=19, speed=195, life=0.65, size=3.3)
                self.texts.append(FloatingText((ent.x, ent.y - 32), "CORE +%d" % award, GOLD, 25))
                continue
            if ent.kind in ("asteroid_big", "asteroid_small", "mine", "debris") \
                    and dist < (ent.radius + 34) * 0.86:
                blocked = self.apply_damage(ent=ent)
                if self.state != "play" or self.dying > 0:
                    self.entities = alive + [e for e in self.entities if e not in alive and e is not ent]
                    return
                if blocked and self.shield_timer <= 0 and ent not in self.entities:
                    continue
                if not blocked:
                    alive.append(ent)
                continue
            alive.append(ent)
        self.entities = alive
        if bank_contact:
            self.bank_hold += dt
            if self.bank_hold >= 0.35:
                self.bank()
        else:
            self.bank_hold = 0.0

    # ------------------------------------------------------------------ draw
    def draw(self, surface=None):
        surface = surface if surface is not None else self.screen
        world = self.world
        world.fill((4, 16, 11))
        dawn = clamp(self.elapsed / ROUND_TIME, 0, 1) if self.state != "title" else 0.0
        self.bg.draw(world, self.time, dawn, self.scroll_speed() if self.state == "play" else 90)
        if self.state == "title":
            self._draw_title(world)
            self._finish_frame(world)
        else:
            self._draw_entities(world)
            if self.state == "play":
                self._draw_oru_beam(world)
            mood = 2 if self.oru_phase == "strike" else 1 if self.oru_phase == "warn" else 0
            taunt = self.oru_taunt if self.oru_taunt_timer > 0 and self.oru_phase != "idle" else None
            sprites.draw_oru(world, self.oru_sprite, ORU_CENTER, self.time, mood, self.ufo, taunt)
            if self.hush_timer > 0 or self.overload_timer > 0:
                self._draw_tractor(world)
            if not self.ufo_destroyed:
                self._draw_ufo(world, self.ufo, 1.0)
            self.particles.draw(world)
            for pts, life in self.zaps:
                pygame.draw.lines(world, (190, 250, 255), False, pts, 3)
            for text in self.texts:
                text.draw(world)
            if self.moth is not None:
                sprites.draw_moth(world, self.moth.x, self.moth.y, self.time, self.moth.seed)
            self._finish_frame(world)
            self._draw_hud(world)
            if self.state == "play" and not getattr(self, "focused", True):
                self._draw_paused(world)
            if self.state == "over":
                self._draw_over(world)
        offset = (0, 0)
        if self.shake > 0:
            mag = 11 * self.shake
            offset = (random.uniform(-mag, mag), random.uniform(-mag, mag))
        surface.blit(world, offset)
        if self.chroma > 0:
            # chromatic-aberration ghosts: cheap, cached-tint-free channel split
            strength = 3 + int(7 * (self.chroma / 0.38))
            strength = max(2, min(8, strength))
            ghost = world.copy()
            ghost.fill((*self.chroma_color, 255), special_flags=pygame.BLEND_RGBA_MULT)
            ghost.set_alpha(int(110 * clamp(self.chroma / 0.38, 0.0, 1.0)))
            surface.blit(ghost, (offset[0] - strength, offset[1]))
            surface.blit(ghost, (offset[0] + strength, offset[1]))
        if self.flash_alpha > 0:
            flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            flash.fill((*self.flash_color, int(self.flash_alpha)))
            surface.blit(flash, (0, 0))
        if self.fade_alpha > 0:
            fade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            fade.fill((2, 6, 14, int(clamp(self.fade_alpha, 0, 255))))
            surface.blit(fade, (0, 0))

    def _finish_frame(self, world):
        """Cinematic finish: vignette, living film grain, and a swaying
        foreground leaf layer that gives the scene real depth."""
        world.blit(self.finish_frames[int(self.time * 7) % len(self.finish_frames)], (0, 0))
        sway = math.sin(self.time * 1.3) * 5
        for base_x, flip in ((26, 1), (WIDTH - 26, -1)):
            for i in range(5):
                x = base_x + flip * i * 26
                y = HEIGHT - 8 - (i % 2) * 16
                tip_x = x + flip * (66 + i * 7) + sway
                pygame.draw.polygon(world, (3, 16, 10),
                                    [(x, y), (tip_x, y - 34 - i * 4), (x + flip * 18, y - 6)])
                pygame.draw.line(world, (16, 52, 30), (x, y), (tip_x, y - 34 - i * 4), 1)
        for i, vx in enumerate((70, 150, 235)):  # hanging vines, top-left
            drop = 44 + i * 16 + math.sin(self.time * 1.1 + i) * 4
            pygame.draw.line(world, (5, 22, 13), (vx, 0), (vx + sway * 0.5, drop), 2)
            pygame.draw.polygon(world, (4, 18, 11),
                                [(vx + sway * 0.5, drop), (vx + 18 + sway * 0.5, drop + 12),
                                 (vx + 2 + sway * 0.5, drop + 22)])

    def _draw_entities(self, world):
        for ent in self.entities:
            # spawn pop-in: overshoot then settle (0.22s), never blocking a read
            scale = 1.0
            if ent.age < 0.22:
                t = ent.age / 0.22
                scale = 0.55 + 0.45 * t + 0.16 * math.sin(t * math.pi) * (1 - t)
            if ent.kind == "bank":
                self._draw_bank(world, ent)
                continue
            if ent.x < WIDTH + 60:  # soft ground shadow grounds every flyer
                sh_w = max(42, int(ent.radius * 3.1))
                shadow = pygame.transform.smoothscale(self.shadow_sprite, (sh_w, max(12, sh_w // 4)))
                shadow.set_alpha(120)
                world.blit(shadow, shadow.get_rect(center=(ent.x, ent.y + 57)))
            if ent.x > WIDTH + 40:
                if ent.kind not in ("crystal", "core", "power") and int(self.time * 6) % 2 == 0:
                    draw_text(world, "!", (WIDTH - 26, ent.y), style="title", size=42, color=RED, outline=2)
                continue
            if ent.kind == "crystal":
                sprites.draw_crystal(world, ent.x, ent.y, ent.radius * scale, self.time, ent.seed)
            elif ent.kind == "power":
                sprites.draw_powerup(world, ent.x, ent.y, ent.subtype, self.time, ent.seed, scale)
            elif ent.kind == "core":
                pulse = 0.5 + 0.5 * math.sin(self.time * 4.0 + ent.seed)
                draw_glow(world, (ent.x, ent.y), 52 + 10 * pulse, (255, 190, 70), int(70 + 60 * pulse))
                sprites.draw_core(world, ent.x, ent.y, self.time, ent.seed)
            elif ent.sprite is not None:
                rotated = pygame.transform.rotozoom(ent.sprite, ent.angle, 0.5 * scale)
                world.blit(rotated, rotated.get_rect(center=(ent.x, ent.y)))
                if ent.kind == "mine" and int(self.time * 5 + ent.seed) % 2 == 0:
                    draw_glow(world, (ent.x, ent.y), 30, RED, 125)
                    pygame.draw.circle(world, (255, 120, 110), (int(ent.x), int(ent.y)), 5)
                if ent.clearable:
                    pygame.draw.circle(world, CYAN, (int(ent.x), int(ent.y - ent.radius - 12)), 3)

    def _draw_bank(self, world, ent):
        x, y = ent.x, ent.y
        pond = pygame.Surface((240, 118), pygame.SRCALPHA)
        pygame.draw.ellipse(pond, (22, 76, 104, 135), pond.get_rect())
        pygame.draw.ellipse(pond, (30, 102, 124, 120), (14, 10, 212, 96))
        pygame.draw.ellipse(pond, (44, 130, 148, 105), (34, 20, 172, 76))
        world.blit(pond, (x - 120, y - 59))
        if self.carried > 0:  # an active bank glows like a landing beacon
            pulse = 0.5 + 0.5 * math.sin(self.time * 3.4)
            draw_glow(world, (x, y), 96 + 14 * pulse, GOLD, int(55 + 45 * pulse))
        # moonlight streaks + drifting ripple rings on the water
        for i, rx in enumerate((58, 92, 128, 164)):
            pygame.draw.line(world, (170, 225, 235), (x - 102 + rx, y - 22 + (i % 2) * 17),
                             (x - 82 + rx, y - 22 + (i % 2) * 17), 1)
        ripple = 10 + (self.time * 22) % 26
        pygame.draw.ellipse(world, (150, 215, 225), (x - ripple * 1.7, y - ripple * 0.72,
                                                     ripple * 3.4, ripple * 1.44), 1)
        pygame.draw.ellipse(world, (96, 178, 205), (x - 102, y - 44, 204, 88), 2)
        for dx, dy, r in ((-36, -5, 35), (32, 6, 43), (2, -15, 29)):
            pygame.draw.circle(world, (30, 110, 54), (int(x + dx), int(y + dy)), r)
            pygame.draw.circle(world, (52, 154, 76), (int(x + dx), int(y + dy)), r - 5)
            pygame.draw.circle(world, (66, 178, 92), (int(x + dx - r * 0.24), int(y + dy - r * 0.24)), r - 11)
            for vein in range(5):  # lily-pad leaf veins
                ang = vein / 5 * math.tau + dx
                pygame.draw.line(world, (36, 126, 60), (x + dx, y + dy),
                                 (x + dx + math.cos(ang) * (r - 8), y + dy + math.sin(ang) * (r - 8)), 1)
        for rx in (-104, 108):  # reeds at the pond edge
            for k in range(3):
                pygame.draw.line(world, (24, 96, 44), (x + rx + k * 5, y + 34),
                                 (x + rx + k * 5 + int(math.sin(self.time * 2 + k) * 3), y + 8 - k * 5), 2)
        pygame.draw.circle(world, (255, 178, 205), (int(x - 18), int(y - 10)),
                           7 + int(math.sin(self.time * 2) * 1.2))
        draw_text(world, "LILY PAD - BANK", (x, y + 66), style="fantasy", size=19,
                  color=(198, 248, 210), outline=1)
        if self.carried > 0 and self.bank_hold > 0:
            frac = min(self.bank_hold / 0.35, 1.0)
            pygame.draw.arc(world, GOLD, (x - 54, y - 54, 108, 108),
                            -math.pi / 2, -math.pi / 2 + math.tau * frac, 6)
        elif self.carried > 0:
            draw_text(world, "FLY HERE TO BANK %d DEW" % self.carried, (x, y - 66),
                      style="fantasy", size=18, color=GOLD, outline=1)

    def _draw_oru_beam(self, world):
        if self.oru_phase == "idle":
            return
        lane_y = LANES_Y[self.oru_lane]
        half = ORU_BEAM_HEIGHT // 2
        rect = pygame.Rect(24, int(lane_y - half), WIDTH - 48, ORU_BEAM_HEIGHT)
        eye_y = ORU_CENTER[1] - 43
        band = pygame.Surface(rect.size, pygame.SRCALPHA)
        if self.oru_phase == "warn":
            blink = 0.55 + 0.45 * math.sin(self.time * 11)
            band.fill((255, 84, 62, int(50 + 42 * blink)))
            for x in range(-20, rect.width + 20, 34):
                shift = int((self.time * 130) % 34)
                pygame.draw.polygon(band, (255, 208, 90, 105),
                                    [(x + shift, rect.height), (x + shift + 9, 0), (x + shift + 18, rect.height)])
            world.blit(band, rect.topleft)
            pygame.draw.rect(world, (255, 120, 90), rect, 3)
            for ex in (ORU_CENTER[0] - 24, ORU_CENTER[0] + 24):
                pygame.draw.line(world, (255, 110, 80), (ex, eye_y), (rect.right - 30, lane_y), 2)
            bounce = int(math.sin(self.time * 9) * 4)
            draw_text(world, "!", (54, lane_y + bounce), style="title", size=52,
                      color=(255, 92, 70), outline=2, glow_color=(170, 30, 10))
            draw_text(world, "ORU'S GAZE - MOVE, HUSH (Z), OR SHIELD (SPACE)", (356, lane_y),
                      style="fantasy", size=20, color=(255, 206, 150), outline=2,
                      alpha=int(180 + 70 * blink))
        else:
            band.fill((186, 226, 255, 215))
            world.blit(band, rect.topleft)
            pygame.draw.rect(world, (255, 255, 255),
                             (rect.left, rect.centery - 11, rect.width, 22))
            pygame.draw.rect(world, (255, 255, 255), rect, 3)
            for ex in (ORU_CENTER[0] - 24, ORU_CENTER[0] + 24):
                pygame.draw.line(world, (255, 255, 255), (ex, eye_y), (rect.right - 30, lane_y), 4)
                pygame.draw.line(world, (170, 225, 255), (ex, eye_y), (rect.left + 20, lane_y), 2)

    def _draw_tractor(self, world):
        x, y = self.ufo.x + 50, self.ufo.y + 12
        reach = min(self.tractor_range(), WIDTH - x - 12)
        cone = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        flicker = 0.82 + 0.18 * math.sin(self.time * 40)
        pygame.draw.polygon(cone, (96, 232, 255, int(50 * flicker)),
                            [(x, y - 8), (x + reach, y - 118), (x + reach, y + 118), (x, y + 8)])
        pygame.draw.polygon(cone, (190, 250, 255, int(66 * flicker)),
                            [(x, y - 4), (x + reach * 0.7, y - 64), (x + reach * 0.7, y + 64), (x, y + 4)])
        world.blit(cone, (0, 0))
        for i in range(5):
            frac = (self.time * 1.7 + i / 5) % 1.0
            rx = x + reach * frac
            r = 8 + frac * 90
            pygame.draw.ellipse(world, (170, 245, 255), (rx - 5, y - r, 10, r * 2), 2)
        pygame.draw.line(world, (220, 252, 255), (x, y), (x + reach, y - 118), 2)
        pygame.draw.line(world, (220, 252, 255), (x, y), (x + reach, y + 118), 2)

    def _draw_ufo(self, world, pos, scale):
        bob = math.sin(self.time * 2.5) * 4 if self.dying <= 0 else 0
        center = (pos.x, pos.y + bob)
        hush = self.hush_timer > 0
        shadow = pygame.transform.smoothscale(self.shadow_sprite, (168, 40))
        shadow.set_alpha(130)
        world.blit(shadow, shadow.get_rect(center=(pos.x, pos.y + 62)))
        glow_radius = (46 + self.carried * 7) * (0.45 if hush else 1.0)
        draw_glow(world, (center[0], center[1] + 22), glow_radius,
                  (110, 160, 255) if hush else GOLD, 80 if hush else 120)
        if self.dying > 0:
            sprite = pygame.transform.rotozoom(self.ufo_sprite, self.ufo_angle, scale * 0.5)
            world.blit(sprite, sprite.get_rect(center=center))
            return
        if self.invuln_timer > 0 and int(self.time * 12) % 2 == 0:
            return
        tilted = pygame.transform.rotozoom(self.ufo_sprite, -self.ufo_angle * 0.55, scale * 0.5)
        world.blit(tilted, tilted.get_rect(center=center))
        # ---- progressive battle damage (visual degradation by lives) ----
        if self.lives == 2:      # medium: cracks + a scorch kiss
            cx, cy = center
            scorch = pygame.Surface((64, 22), pygame.SRCALPHA)
            pygame.draw.ellipse(scorch, (18, 14, 12, 130), scorch.get_rect())
            world.blit(scorch, (cx + 12, cy + 2))
            for pts in (((-52, -4), (-38, 3), (-44, 10)), ((30, -8), (40, 1), (36, 8))):
                pygame.draw.lines(world, (14, 12, 10), False,
                                  [(cx + a, cy + b) for a, b in pts], 1)
                pygame.draw.lines(world, (190, 214, 210), False,
                                  [(cx + a, cy + b - 1) for a, b in pts], 1)
        elif self.lives == 1:    # critical: heavy cracks, big scorch
            cx, cy = center
            scorch = pygame.Surface((110, 34), pygame.SRCALPHA)
            pygame.draw.ellipse(scorch, (14, 10, 9, 165), scorch.get_rect())
            pygame.draw.ellipse(scorch, (40, 26, 18, 110), (22, 6, 66, 22))
            world.blit(scorch, (cx - 6, cy - 2))
            for pts in (((-58, -6), (-42, 2), (-50, 12), (-36, 16)),
                        ((18, -10), (30, 0), (24, 10), (40, 14)),
                        ((-14, -12), (-6, -2), (-16, 8))):
                pygame.draw.lines(world, (10, 9, 8), False,
                                  [(cx + a, cy + b) for a, b in pts], 2)
                pygame.draw.lines(world, (206, 226, 224), False,
                                  [(cx + a, cy + b - 2) for a, b in pts], 1)
            if int(self.time * 17) % 3 == 0:   # dome light stutters
                draw_glow(world, (cx, cy - 26), 26, (255, 120, 70), 90)
        for i in range(7):
            lx = center[0] - 66 + i * 22
            ly = center[1] + 17 + abs(i - 3) * 2.2
            on = (int(self.time * 9) + i) % 7 < 3
            if self.lives == 1:   # critical damage: lights flicker erratically
                on = (int(self.time * 23) + i * 5) % 4 < 2
            color = [(92, 235, 255), (64, 255, 170), (255, 213, 92)][i % 3]
            pygame.draw.circle(world, color if on and not hush else (34, 84, 100),
                               (int(lx), int(ly)), 4 if on else 3)
            if on and not hush:
                draw_glow(world, (lx, ly), 14, color, 120)
        beacon = 0.5 + 0.5 * math.sin(self.time * 6)
        pygame.draw.circle(world, (150, 190, 255) if hush else (255, 90, 80),
                           (int(center[0]), int(center[1] - 47)), 4)
        if beacon > 0.6:
            draw_glow(world, (center[0], center[1] - 47), 18,
                      (150, 190, 255) if hush else (255, 90, 80), 110)
        if hush:
            draw_text(world, "HUSHED", (center[0], center[1] - 62), style="fantasy", size=16,
                      color=(170, 205, 255), outline=1)
        if self.shield_timer > 0:
            r = 72 + math.sin(self.time * 7) * 4
            draw_glow(world, center, r + 16, CYAN, 62)
            pygame.draw.circle(world, (150, 240, 255), (int(center[0]), int(center[1])), int(r), 3)
            for k in range(3):
                arc_rect = pygame.Rect(center[0] - r, center[1] - r, r * 2, r * 2)
                start_a = self.time * 2.2 + k * (math.tau / 3)
                pygame.draw.arc(world, (220, 252, 255), arc_rect, start_a, start_a + 0.85, 4)

    # ------------------------------------------------------------------- HUD
    def hud_panel(self, world, x, y, w, h, accent=CYAN, alpha=168):
        """Cached translucent neon panel (drawn once per size, then blitted)."""
        key = (w, h, tuple(accent), alpha)
        panel = self._panel_cache.get(key)
        if panel is None:
            panel = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.rect(panel, (8, 18, 38, alpha), panel.get_rect(), border_radius=13)
            pygame.draw.rect(panel, (accent[0], accent[1], accent[2], 82),
                             panel.get_rect(), 1, border_radius=13)
            pygame.draw.rect(panel, (accent[0], accent[1], accent[2], 34),
                             (2, 2, w - 4, 2), border_radius=1)
            self._panel_cache[key] = panel
        world.blit(panel, (x, y))

    def draw_lives(self, world, x, y):
        for i in range(START_LIVES):
            cx = x + i * 30 + 12
            color = (255, 92, 104) if i < self.lives else (40, 58, 74)
            pts = [(cx, y + 21), (cx - 11, y + 11), (cx - 6, y + 3),
                   (cx, y + 9), (cx + 6, y + 3), (cx + 11, y + 11)]
            pygame.draw.polygon(world, color, pts)
            if i < self.lives:
                pulse = 0.5 + 0.5 * math.sin(self.time * 3.0 + i * 0.7)
                draw_glow(world, (cx, y + 11), 14, (255, 90, 100), int(45 + 45 * pulse))

    def _draw_hud(self, world):
        self.hud_panel(world, 12, 8, 344, 80, accent=CYAN)
        self.hud_panel(world, 368, 8, 180, 80, accent=DEW)
        self.hud_panel(world, 560, 8, 380, 80, accent=NEON)
        self.hud_panel(world, 1088, 8, 180, 80, accent=(255, 178, 92))
        draw_text(world, "SCORE %06d" % int(self.score), (24, 14), style="arcade", size=17,
                  color=GOLD, align="topleft", outline=1)
        draw_text(world, "BEST %06d" % max(self.high_score, int(self.score)), (24, 46),
                  style="arcade", size=11, color=(158, 220, 188), align="topleft")
        self.draw_lives(world, 36, 60)
        draw_text(world, "DIST %.1f km" % self.distance_km, (344, 44), style="arcade", size=11,
                  color=NEON, align="topright")
        draw_text(world, "CARRIED", (458, 24), style="fantasy", size=15,
                  color=(180, 226, 220))
        for i in range(MAX_CARRIED):
            pos = (386 + i * 20, 58)
            color = DEW if i < self.carried else (50, 70, 66)
            pygame.draw.circle(world, color, pos, 5)
            pygame.draw.polygon(world, color, [(pos[0] - 3, pos[1] - 3), (pos[0] + 3, pos[1] - 3), (pos[0], pos[1] - 9)])
        # signal (banked) + dawn (time) bars, centre top
        bar = pygame.Rect(WIDTH // 2 - 30, 16, 300, 12)
        pygame.draw.rect(world, (30, 64, 46), bar, border_radius=6)
        pygame.draw.rect(world, NEON, (bar.left, bar.top, int(bar.width * self.signal_percent()), bar.height),
                         border_radius=6)
        draw_text(world, "SIGNAL %d%%" % int(self.signal_percent() * 100), (WIDTH // 2 + 120, 38),
                  style="fantasy", size=15, color=(190, 245, 215))
        dawn_bar = pygame.Rect(WIDTH // 2 - 30, 58, 300, 8)
        pygame.draw.rect(world, (52, 48, 40), dawn_bar, border_radius=4)
        pygame.draw.rect(world, (255, 178, 92),
                         (dawn_bar.left, dawn_bar.top, int(dawn_bar.width * clamp(self.elapsed / ROUND_TIME, 0, 1)), 8),
                         border_radius=4)
        remaining = max(0.0, ROUND_TIME - self.elapsed)
        draw_text(world, "DAWN %d:%02d" % (int(remaining) // 60, int(remaining) % 60),
                  (WIDTH - 24, 14), style="arcade", size=15, color=(255, 226, 160), align="topright")
        draw_text(world, "BANKED %d DEW" % self.banked_dew, (WIDTH - 24, 44), style="fantasy",
                  size=16, color=(190, 240, 220), align="topright")
        if self.combo > 1:
            draw_text(world, "COMBO x%d" % self.combo, (WIDTH // 2, 76), style="fantasy", size=17, color=GOLD)
        self.hud_panel(world, 12, HEIGHT - 74, 248, 62, accent=CYAN, alpha=150)
        self.hud_panel(world, WIDTH - 284, HEIGHT - 74, 272, 62, accent=(170, 200, 255), alpha=150)
        self._ability_bar(world, (24, HEIGHT - 62), "MOUTH (Z)  HUSH", CYAN,
                          self.hush_cooldown, HUSH_COOLDOWN, self.hush_timer > 0)
        self._ability_bar(world, (WIDTH - 272, HEIGHT - 62), "BLINK (SPACE)  SHIELD", (170, 200, 255),
                          self.shield_cooldown, SHIELD_COOLDOWN, self.shield_timer > 0)
        self._draw_effect_chips(world)
        draw_text(world, "Head = fly    Mouth = Hush    Blink = Shield    (keyboard works too)", (WIDTH // 2, HEIGHT - 30),
                  style="body", size=15, color=(168, 216, 188))
        if self.banner_timer > 0:
            draw_text(world, self.banner, (WIDTH // 2, 118), style="fantasy", size=28,
                      color=(255, 196, 92), outline=2,
                      alpha=170 + int(80 * math.sin(self.time * 7)))
        elif self.oru_phase == "idle" and any(
                e.kind not in ("crystal", "core", "bank") and e.lane == self.lane
                and 0 < e.x - self.ufo.x < 760 for e in self.entities):
            draw_text(world, "HAZARD IN YOUR LANE - MOVE!", (WIDTH // 2, 118), style="fantasy",
                      size=25, color=RED, outline=2, alpha=170 + int(80 * math.sin(self.time * 8)))

    @staticmethod
    def _ability_bar(world, pos, label, color, cooldown, cooldown_max, active):
        x, y = pos
        draw_text(world, label, (x, y), style="fantasy", size=17, color=color, align="topleft")
        bar = pygame.Rect(x, y + 23, 158, 12)
        pygame.draw.rect(world, (34, 56, 48), bar, border_radius=5)
        if active:
            fill_w, text = bar.width, "ACTIVE"
        elif cooldown <= 0:
            fill_w, text = bar.width, "READY"
        else:
            fill_w, text = int(bar.width * (1 - cooldown / cooldown_max)), "..."
        pygame.draw.rect(world, color, (bar.left, bar.top, fill_w, bar.height), border_radius=5)
        draw_text(world, text, (bar.right + 10, y + 21), style="arcade", size=9,
                  color=color, align="topleft")

    def _draw_effect_chips(self, world):
        """Live countdown chips for active power-ups, centre-bottom."""
        chips = []
        if self.overload_timer > 0:
            chips.append(("TRACTOR OVERLOAD", self.overload_timer / OVERLOAD_TIME, (216, 140, 255)))
        if self.chrono_timer > 0:
            chips.append(("CHRONO-SLOW", self.chrono_timer / CHRONO_TIME, (130, 180, 255)))
        if self.mult_timer > 0:
            chips.append(("SCORE x2", self.mult_timer / MULTIPLIER_TIME, GOLD))
        if not chips:
            return
        w, gap = 176, 12
        x = WIDTH // 2 - (len(chips) * w + (len(chips) - 1) * gap) // 2
        for label, frac, color in chips:
            self.hud_panel(world, x, HEIGHT - 112, w, 34, accent=color, alpha=150)
            draw_text(world, label, (x + w // 2, HEIGHT - 100), style="arcade", size=10, color=color)
            pygame.draw.rect(world, color, (x + 10, HEIGHT - 86, int((w - 20) * clamp(frac, 0, 1)), 3))
            x += w + gap

    # ------------------------------------------------------------- title/over
    def _draw_paused(self, world):
        veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        veil.fill((2, 8, 6, 190))
        world.blit(veil, (0, 0))
        draw_text(world, "PAUSED - GAME WINDOW NOT IN FOCUS", (WIDTH // 2, HEIGHT // 2 - 20),
                  style="title", size=54, color=GOLD, outline=3)
        draw_text(world, "Click this window once so the gesture keys reach it", (WIDTH // 2, HEIGHT // 2 + 44),
                  style="fantasy", size=26, color=(214, 240, 222), outline=1)

    def _draw_title(self, world):
        sprites.draw_oru(world, self.oru_sprite_title, (1076, 196), self.time, 0,
                         (360, 330), "WHO STEALS MY SIGNAL?")
        orbit = pygame.Vector2(360 + math.cos(self.title_orbit * 0.8) * 120,
                               330 + math.sin(self.title_orbit * 1.2) * 26)
        saved = self.ufo
        self.ufo = orbit
        self._draw_ufo(world, orbit, 1.2)
        self.ufo = saved
        draw_text(world, "HUSH SIGNAL", (560, 112), style="title", size=96, color=GOLD,
                  outline=3, letter_spacing=3, wave_amp=3.2, time=self.time,
                  glow_color=(176, 100, 20))
        draw_text(world, "ASTRO-HOLLOW RESCUE", (560, 176), style="arcade", size=21,
                  color=CYAN, outline=1, letter_spacing=3)
        lines = [
            "Old Oru has swallowed the mothership's signal in his cosmic garden.",
            "Pilot Prajju in Astro-1: harvest dew crystals, bank them on Lily Pads,",
            "dodge the nebula hazards - and never glow too brightly under his gaze.",
        ]
        for i, line in enumerate(lines):
            draw_text(world, line, (560, 222 + i * 27), style="fantasy", size=20,
                      color=(204, 240, 216), outline=1)
        self.hud_panel(world, WIDTH // 2 - 440, 424, 880, 158, accent=CYAN, alpha=132)
        draw_text(world, "MIC x OPENAI  -  BUILD HOURS: GAMES ZONE", (WIDTH // 2, 404),
                  style="arcade", size=12, color=(150, 225, 255), letter_spacing=2)
        controls = [
            "HEAD up / down / left / right  =  fly (hold the gesture to keep flying)",
            "OPEN MOUTH (Z)  =  HUSH TRACTOR: dim glow + pull cores + clear small hazards",
            "BLINK (SPACE)  =  PULSE SHIELD - only fires when danger is near",
            "Keyboard works too: Arrows, Z, Space  -  glowing orbs are power-ups",
            "Carry more dew for a bigger bank bonus - but Oru will hunt your glow",
        ]
        for i, line in enumerate(controls):
            draw_text(world, line, (WIDTH // 2, 452 + i * 29), style="body", size=19,
                      color=(208, 240, 218) if i < 2 else (174, 218, 192))
        flash = 198 + int(52 * math.sin(self.time * 4.4))
        draw_text(world, "Press Z to start", (WIDTH // 2, 610), style="arcade", size=24,
                  color=GOLD, outline=1, alpha=flash)
        draw_text(world, "(open your mouth, or press Z)", (WIDTH // 2, 644), style="fantasy", size=18,
                  color=(190, 230, 200), alpha=flash)
        if self.high_score:
            draw_text(world, "Best score: %d" % self.high_score, (WIDTH // 2, 676),
                      style="fantasy", size=18, color=(180, 226, 198))
        self.particles.draw(world)

    def _draw_over(self, world):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((3, 8, 6, 184))
        world.blit(overlay, (0, 0))
        if self.win:
            heading = self.outcome or "DAWN BREAKS!"
            color = NEON if self.signal_percent() >= 0.5 else GOLD
            story = ("The Hollow sings the signal home. Prajju did it."
                     if self.signal_percent() >= 0.5 else
                     "You outran the dawn, little firefly. The signal waits for tonight.")
        else:
            heading, color = "ORU PREVAILS", RED
            story = "The garden falls silent... but fireflies always fly again."
        draw_text(world, heading, (WIDTH // 2, 196), style="title", size=84, color=color,
                  outline=3, letter_spacing=2, wave_amp=2.4, time=self.time,
                  glow_color=(150, 40, 20) if not self.win else (30, 120, 70))
        draw_text(world, story, (WIDTH // 2, 266), style="fantasy", size=25,
                  color=(222, 242, 226), outline=1)
        self.hud_panel(world, WIDTH // 2 - 370, 302, 740, 148,
                       accent=GOLD if self.win else RED, alpha=150)
        draw_text(world, "FINAL SCORE  %d" % int(self.score), (WIDTH // 2, 330),
                  style="arcade", size=25, color=GOLD, outline=1)
        draw_text(world, "Signal %d%%  -  Banked %d dew  -  Cores %d  -  Cleared %d"
                  % (int(self.signal_percent() * 100), self.banked_dew, self.cores, self.cleared),
                  (WIDTH // 2, 380), style="fantasy", size=21, color=(198, 238, 212))
        draw_text(world, "Distance %.1f km  -  Near misses %d  -  Best combo x%d  -  Best streak x%d"
                  % (self.distance_km, self.near_misses, self.max_combo, self.best_streak),
                  (WIDTH // 2, 412), style="fantasy", size=21, color=(198, 238, 212))
        if self.over_timer >= MENU_LOCK:
            flash = 198 + int(52 * math.sin(self.time * 4.4))
            draw_text(world, "Press Z to play again", (WIDTH // 2, 492), style="arcade",
                      size=22, color=GOLD, outline=1, alpha=flash)
            draw_text(world, "(open your mouth, or press Z)", (WIDTH // 2, 528), style="fantasy",
                      size=18, color=(190, 230, 200), alpha=flash)
        else:
            draw_text(world, "one moment...", (WIDTH // 2, 492), style="fantasy", size=20,
                      color=(168, 200, 180))
