"""check_combined.py - compliance + simulation checks for HUSH SIGNAL.
Run: python check_combined.py"""
import os
import re
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(("PASS  " if ok else "FAIL  ") + name + ((" - " + detail) if detail and not ok else ""))


def main():
    import pygame
    pygame.init()
    screen = pygame.display.set_mode((1280, 720))

    game_files = ["main.py", "game.py", "controls.py", "audio.py",
                  "sprites.py", "background.py", "graphics.py", "config.py",
                  "face_controls.py"]
    src = ""
    for name in game_files:
        with open(os.path.join(HERE, name), encoding="utf-8") as fh:
            src += fh.read() + "\n"
    allowed = {"K_UP", "K_DOWN", "K_LEFT", "K_RIGHT", "K_z", "K_SPACE"}
    used = set(re.findall(r"\bK_[A-Za-z_]+", src))
    check("only the six allowed key constants anywhere", used <= allowed, str(used - allowed))
    check("no mouse input anywhere", "mo" + "use" not in src.lower())
    check("states title/play/over exist", all('"%s"' % s in src for s in ("title", "play", "over")))
    check("title says 'Press Z to start' (workshop rule)", "Press Z to start" in src)
    check("game over says 'Press Z to play again'", "Press Z to play again" in src)
    check("no SPACE start/restart prompts (a blink must not skip screens)",
          "Press SPACE to start" not in src and "Press SPACE to restart" not in src)

    import config
    check("Oru warning never below 1.8s", config.ORU_WARN_MIN >= 1.8)
    check("3 lanes and 4 grid columns", len(config.LANES_Y) == 3 and len(config.COLUMNS_X) == 4)
    check("round is 1-3 minutes", 60 <= config.ROUND_TIME <= 180)

    import game as gm
    g = gm.Game(screen)
    g.save_enabled = False
    check("starts on title", g.state == "title")
    check("sound bank built", g.audio.enabled and len(g.audio.sounds) >= 14)
    if g.audio.enabled:
        check("hit and death sounds clearly differ",
              g.audio.sounds["death"].get_length() > g.audio.sounds["hit"].get_length() * 2)
    # Oru texture richness: the painted sprite must use many colours
    oru = g.oru_sprite
    colors = set()
    for x in range(0, oru.get_width(), 6):
        for y in range(0, oru.get_height(), 6):
            colors.add(oru.get_at((x, y))[:3])
    check("Oru sprite is richly textured (>40 sampled colours)", len(colors) > 40, "%d colours" % len(colors))
    check("cinematic finish present (vignette, grain, soft shadows)",
          hasattr(g, "vignette") and len(getattr(g, "grain_frames", [])) == 3
          and hasattr(g, "shadow_sprite"))
    ufo_colors = set()
    for x in range(0, g.ufo_sprite.get_width(), 5):
        for y in range(0, g.ufo_sprite.get_height(), 5):
            if g.ufo_sprite.get_at((x, y)).a > 0:
                ufo_colors.add(g.ufo_sprite.get_at((x, y))[:3])
    check("UFO hull is richly textured (>30 sampled colours)", len(ufo_colors) > 30,
          "%d colours" % len(ufo_colors))

    g.handle_action("space")
    check("a natural blink (SPACE) never starts the game from the title", g.state == "title")
    g.handle_action("z")
    check("Z (open mouth) starts from title", g.state == "play")
    # free-range flight: tap = nudge, held gesture = continuous smooth flight
    x0 = g.ufo.x
    g.handle_action("right")
    for _ in range(30):
        g.update(1 / 60)
    check("a tap/pulse nudges the UFO (no lane snapping)", g.ufo.x > x0 + 10)
    check("held input uses get_pressed() state polling", "get_pressed" in src)
    y0 = g.ufo.y
    g.set_held({"up"})
    for _ in range(30):
        g.update(1 / 60)
    held_travel = y0 - g.ufo.y
    g.set_held(set())
    y1 = g.ufo.y
    for _ in range(30):
        g.update(1 / 60)
    check("held gesture flies continuously, release glides to a stop",
          held_travel > 60 and 0 <= y1 - g.ufo.y < 45 and g.ufo_vel.length() < 12)
    g.ufo.x = config.UFO_BOUNDS[0] + 2
    g.set_held({"left"})
    for _ in range(60):
        g.update(1 / 60)
    g.set_held(set())
    check("flight is clamped inside the safe bounds", g.ufo.x >= config.UFO_BOUNDS[0])
    g.ufo.y = config.LANES_Y[0] + 10
    g.update(1 / 60)
    check("nearest threat band still tracked for Oru's gaze", g.lane == 0)

    # crystal carry -> glow risk -> bank on a Lily Pad
    g.entities.clear()
    g.oru_timer = 999
    crystal = gm.Entity("crystal", g.lane, g.ufo.x + 4, g.ufo.y, 25)
    g.entities.append(crystal)
    g.update(1 / 60)
    check("touching a dew crystal carries it", g.carried == 1)
    bank = gm.Entity("bank", g.lane, g.ufo.x, g.ufo.y, 74)
    g.entities.append(bank)
    score0 = g.score
    for _ in range(30):
        g.update(1 / 60)
        if g.carried == 0:
            break
    check("resting on a Lily Pad banks dew for points + signal",
          g.carried == 0 and g.score > score0 and g.banked_dew == 1 and g.signal_units >= 1)

    # Z: Hush Tractor dims vs Oru AND pulls cores AND clears small hazards
    g.entities.clear()
    g.hush_cooldown = 0
    g.oru_phase = "idle"
    check("accidental open-mouth Z with nothing to hush is ignored and free",
          not g.activate_hush() and g.hush_cooldown == 0 and g.hush_timer <= 0)
    core = gm.Entity("core", None, g.ufo.x + 200, g.ufo.y + 70, 22)
    g.entities.append(core)
    check("Z activates the Hush Tractor when it can help", g.activate_hush())
    d0 = abs(core.x - g.ufo.x)
    for _ in range(8):
        g.update(1 / 60)
    check("tractor pulls a between-lane core closer", abs(core.x - g.ufo.x) < d0 or core not in g.entities)
    g.entities.clear()
    g.hush_timer = config.HUSH_TIME
    small = gm.Entity("asteroid_small", g.lane, g.ufo.x + 170, g.ufo.y, 24)
    g.entities.append(small)
    cleared0 = g.cleared
    for _ in range(6):
        g.update(1 / 60)
    check("tractor clears a SMALL hazard", small not in g.entities and g.cleared == cleared0 + 1)

    # Oru gaze: dimmed = safe, bright = one life (not instant death), shield = save
    g.entities.clear()
    g.bank_timer_spawn = 999
    g.crystal_timer = g.hazard_timer = g.core_timer = 999
    g.invuln_timer = 0
    g.hush_timer = config.HUSH_TIME
    g.start_oru_attack(forced_lane=g.lane)
    check("Oru attack opens with a warning phase", g.oru_phase == "warn" and g.oru_warn_duration >= 1.8)
    lives0 = g.lives
    g._oru_strike()
    check("hushed (dim) player is safe from the gaze", g.lives == lives0)
    g.hush_timer = 0
    g.shield_timer = 0
    g.start_oru_attack(forced_lane=g.lane)
    g._oru_strike()
    check("bright player in the gaze loses exactly one life", g.lives == lives0 - 1 and g.state == "play")
    g.invuln_timer = 0
    g.hush_timer = 0
    g.oru_phase = "idle"
    g.entities.clear()
    g.shield_cooldown = 0
    g.shield_timer = 0
    check("accidental blink (SPACE) with no danger is ignored and free",
          not g.activate_shield() and g.shield_cooldown == 0)
    g.start_oru_attack(forced_lane=g.lane)
    g.activate_shield()
    lives1 = g.lives
    g._oru_strike()
    check("pulse shield blocks the gaze once", g.lives == lives1 and g.shield_timer <= 0)

    # hazard collision without shield: one life; last life: death -> over
    g.entities.clear()
    g.invuln_timer = 0
    big = gm.Entity("asteroid_big", g.lane, g.ufo.x + 8, g.ufo.y, 38)
    g.entities.append(big)
    lives2 = g.lives
    g.update(1 / 60)
    check("hazard collision costs one life, not the run", g.lives == lives2 - 1 and g.state == "play")
    g.lives = 1
    g.invuln_timer = 0
    g.apply_damage(source="hazard")
    check("losing the last life starts the death sequence", g.dying > 0)
    for _ in range(110):
        g.update(1 / 60)
    check("death sequence ends at game over", g.state == "over" and not g.win and g.ufo_destroyed)
    g.over_timer = 0.9
    g.handle_action("z")
    check("Z is ignored for the first second of game over", g.state == "over")
    g.over_timer = 1.0
    g.handle_action("space")
    check("a blink (SPACE) never restarts from game over", g.state == "over")
    g.handle_action("z")
    check("Z restarts from game over after lockout", g.state == "play")

    # moth decoy draws the gaze
    g2 = gm.Game(screen)
    g2.save_enabled = False
    g2.start_game()
    g2.spawn_moth()
    moth_lane_hits = 0
    for _ in range(30):
        g2.moth.lane = 0
        g2.moth.y = config.LANES_Y[0]
        g2.start_oru_attack()
        if g2.oru_lane == 0:
            moth_lane_hits += 1
        g2.oru_phase = "idle"
    check("moth decoy usually draws Oru's gaze", moth_lane_hits >= 12, "%d/30" % moth_lane_hits)

    # fairness + win
    spawner = gm.Game(screen)
    spawner.save_enabled = False
    spawner.start_game()
    wall_free = True
    for _ in range(300):
        spawner.spawn_hazard()
        lanes = {e.lane for e in spawner.entities
                 if e.kind not in ("crystal", "core", "bank") and e.x > config.WIDTH - 260}
        if lanes >= {0, 1, 2}:
            wall_free = False
            break
        for e in spawner.entities:
            e.x -= 130
    check("hazards never wall off all 3 lanes", wall_free)
    g.elapsed = config.ROUND_TIME - 0.01
    g.state = "play"
    g.dying = 0
    g.lives = 2
    g.update(1 / 60)
    check("surviving to dawn wins the round", g.state == "over" and g.win)

    # senior polish pass: pacing, motion, FX, UI (rules unchanged)
    pace = gm.Game(screen)
    pace.save_enabled = False
    pace.elapsed = 0.0
    calm_scroll = pace.scroll_speed()
    pace.elapsed = config.ROUND_TIME / 2
    mid_difficulty = pace.difficulty()
    pace.elapsed = config.ROUND_TIME - 1
    check("smoothstep difficulty: calm opening, hard dawn",
          calm_scroll == config.BASE_SCROLL and 0.4 < mid_difficulty < 0.6
          and pace.difficulty() > 0.95 and config.OPENING_CALM_SECONDS >= 10)
    pace.start_game()
    check("background music loop starts with play", pace.audio.music_playing)
    pace.apply_damage("test hit")
    check("damage fires chromatic-aberration feedback", pace.chroma > 0)
    pace.particles.shockwave(pace.ufo, config.CYAN)
    ring_count = len(pace.particles.rings)
    pace.particles.update(0.1)
    check("shockwave rings emit and expand", ring_count == 1 and len(pace.particles.rings) == 1)
    pace.draw(pygame.Surface((1280, 720)))
    check("HUD uses cached neon panels + heart lives",
          len(pace._panel_cache) >= 3 and hasattr(pace, "draw_lives"))

    # damage states, power-ups, music, eagle-owl
    dmg = gm.Game(screen)
    dmg.save_enabled = False
    dmg.start_game()
    dmg.entities.clear()
    dmg.crystal_timer = dmg.hazard_timer = dmg.core_timer = dmg.powerup_timer = 999
    dmg.lives = 1
    dmg.particles.items.clear()
    for _ in range(14):
        dmg.update(1 / 60)
    check("critical damage (1 life) pours smoke/spark particles",
          any(p.color in ((104, 104, 104), (150, 150, 150)) for p in dmg.particles.items))
    surf2 = pygame.Surface((1280, 720))
    ok = True
    try:
        for lives in (3, 2, 1):
            dmg.lives = lives
            dmg.draw(surf2)
    except Exception as exc:  # noqa: BLE001
        ok = False
        print("damage render error:", exc)
    check("all 3 progressive damage states render", ok)

    pup = gm.Game(screen)
    pup.save_enabled = False
    pup.start_game()
    pup.entities.clear()
    pup.crystal_timer = pup.hazard_timer = pup.core_timer = pup.powerup_timer = 999
    ent = pup.spawn_powerup()
    check("power-ups spawn as distinct orbs", ent.kind == "power" and ent.subtype in
          ("shield", "overload", "chrono", "multi"))
    pup.shield_cooldown = 5.0
    pup.apply_powerup("shield")
    check("Phase Shield Booster instantly shields + recharges",
          pup.shield_timer > 0 and pup.shield_cooldown == 0)
    pup.apply_powerup("overload")
    far = gm.Entity("crystal", 0, pup.ufo.x + 700, pup.ufo.y, 25)
    pup.entities.append(far)
    fx = far.x
    for _ in range(10):
        pup.update(1 / 60)
    check("Tractor Overload vacuums dew from across the screen",
          pup.overload_timer > 0 and far.x < fx - 30)
    pup.apply_powerup("chrono")
    probe = gm.Entity("asteroid_small", 2, 1100, config.LANES_Y[2], 24)
    pup.entities.append(probe)
    px = probe.x
    pup.update(1 / 60)
    slowed = (px - probe.x) / (pup.scroll_speed() * (1 / 60))
    check("Chrono-Slow cuts world/hazard speed to ~55%",
          pup.chrono_timer > 0 and 0.45 < slowed < 0.65, "%.2f" % slowed)
    pup.apply_powerup("multi")
    pup.carried = 2
    s0 = pup.score
    pup.bank()
    check("Score Multiplier Core doubles banked points",
          pup.mult_timer > 0 and pup.score - s0 >= 2 * 2 * config.BANK_POINTS_PER_DEW * 0.9)
    pup.finish(win=True)
    check("music stops when the round ends", not pup.audio.music_playing)
    eye = g.oru_sprite.get_at((134, 88))[:3]
    check("Oru has piercing amber-orange eagle-owl eyes",
          eye[0] > 180 and 60 < eye[1] < 190 and eye[2] < 90, str(eye))

    # built-in face/head gesture control (camera optional, keyboard safe)
    import face_controls
    check("game loop integrates the face controller",
          "FaceGestureController" in src and "face.pop_actions()" in src
          and "face.held_actions()" in src)
    model = os.path.join(HERE, "assets", "models", "face_landmarker.task")
    if os.path.exists(model):
        check("face model bundled for MediaPipe Tasks", os.path.getsize(model) > 1_000_000)
    else:
        print("INFO  assets/models/face_landmarker.task not in this folder (only needed for --camera mode)")
    fc = face_controls.FaceGestureController()
    check("keyboard fallback: no camera, no held gestures, no crash",
          not fc.enabled and fc.held_actions() == set() and fc.pop_actions() == [])
    for _ in range(40):
        fc.process_ratios(0.0, 0.85, 0.05, 0.30)
    check("neutral pose auto-calibrates", fc.calibrated)
    check("head turn right / look up become held arrows",
          fc.process_ratios(0.35, 0.85, 0.05, 0.30) == {"right"}
          and fc.process_ratios(0.0, 0.55, 0.05, 0.30) == {"up"})
    fc.process_ratios(0.0, 0.85, 0.45, 0.30)
    first = fc.pop_actions()
    fc.process_ratios(0.0, 0.85, 0.45, 0.30)   # mouth held open: no repeat
    check("open mouth fires Z once (edge-triggered)", first == ["z"] and fc.pop_actions() == [])
    fc.process_ratios(0.0, 0.85, 0.05, 0.10)   # blink
    check("blink fires Space once", fc.pop_actions() == ["space"])
    fc.process_ratios(0.0, 1.25, 0.05, 0.10)   # nod down lowers EAR too
    check("nodding down never false-fires the shield", fc.pop_actions() == [])
    os.environ["HUSH_NO_CAMERA"] = "1"
    fc2 = face_controls.FaceGestureController()
    check("HUSH_NO_CAMERA=1 cleanly disables the camera", fc2.start() is False and not fc2.enabled)
    del os.environ["HUSH_NO_CAMERA"]

    # whole-screen animated world
    check("world has 3 star layers, nebulae, fireflies, grass",
          len(g.bg.layers) == 3 and len(g.bg.nebulae) >= 6
          and len(g.bg.fireflies) >= 10 and len(g.bg.grass) >= 60)
    surf = pygame.Surface((1280, 720))
    ok = True
    try:
        g.state = "title"
        g.draw(surf)
        g.start_game()
        g.activate_hush()
        for _ in range(15):
            g.update(1 / 60)
        g.start_oru_attack(forced_lane=g.lane)
        g.draw(surf)
        g.oru_phase = "strike"
        g.draw(surf)
        g.state = "over"
        g.draw(surf)
    except Exception as exc:  # noqa: BLE001
        ok = False
        print("render error:", exc)
    check("title, beam-warning, strike and game-over frames render", ok)

    # ---- demo-day / head-friendly additions
    import controls as ctl
    check("built-in camera is ON by default and --no-camera turns it off",
          'USE_BUILTIN_CAMERA = "--no-camera" not in sys.argv' in src)
    check("camera failures are explained on screen (fix hints)", "_draw_camera_notice" in src)
    pf = gm.Game(screen)
    pf.save_enabled = False
    pf.start_game()
    pf.set_focus(False)
    e0 = pf.elapsed
    for _ in range(30):
        pf.update(1 / 60)
    check("losing window focus pauses the round (no unfair deaths)", pf.elapsed == e0)
    pf.draw(pygame.Surface((1280, 720)))
    pf.set_focus(True)
    for _ in range(30):
        pf.update(1 / 60)
    check("regaining focus resumes the round", pf.elapsed > e0)

    fake = {}

    class FakeKeys:
        def __getitem__(self, k):
            return fake.get(k, False)

    real_get_pressed = pygame.key.get_pressed
    pygame.key.get_pressed = lambda: FakeKeys()
    ih = ctl.InputHandler()
    fake[pygame.K_LEFT] = True
    check("held arrow reads as held", "left" in ih.held_actions())
    fake.clear()
    check("a flickering gesture release is bridged for ~0.12s", "left" in ih.held_actions())
    pygame.time.wait(220)
    check("...and the input stops cleanly afterwards", ih.held_actions() == set())
    fake[pygame.K_LEFT] = True
    fake[pygame.K_RIGHT] = True
    check("left+right held together cancel out (never both active)", ih.held_actions() == set())
    pygame.key.get_pressed = real_get_pressed

    print("\n%d/%d checks passed" % (sum(RESULTS), len(RESULTS)))
    pygame.quit()
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
