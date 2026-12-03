"""
audio.py — all sound is synthesised 8-bit style. No audio files.
Distinct by design: `hit` is a short harsh buzz-thud, `death` is a long
dark tolling descent, `beam` is Oru's gaze striking, `bank` is a happy
arpeggio. To change a sound, edit its recipe in SoundBank._build().
"""
import math
import random
from array import array

import pygame

_RATE = 22050


def _to_sound(samples):
    data = array("h", [int(max(-1.0, min(1.0, s)) * 32767) for s in samples])
    return pygame.mixer.Sound(buffer=data.tobytes())


def _env(t, dur, attack=0.008):
    if t < attack:
        return t / attack
    return max(0.0, 1.0 - (t - attack) / max(dur - attack, 0.001)) ** 1.35


def _note(freq, dur, wave="sine", vol=0.4, slide_to=None, delay=0.0, total=None):
    total = total if total is not None else delay + dur
    out = [0.0] * int(total * _RATE)
    start, count = int(delay * _RATE), int(dur * _RATE)
    for i in range(count):
        if start + i >= len(out):
            break
        t = i / _RATE
        f = freq if slide_to is None else freq + (slide_to - freq) * (t / dur)
        ph = 2 * math.pi * f * t
        if wave == "square":
            v = 0.6 if math.sin(ph) >= 0 else -0.6
        elif wave == "dark":
            v = math.sin(ph) + 0.35 * math.sin(3 * ph) + 0.14 * math.sin(5 * ph)
        else:
            v = math.sin(ph)
        out[start + i] += v * vol * _env(t, dur)
    return out


def _noise(dur, vol=0.35, delay=0.0, total=None):
    total = total if total is not None else delay + dur
    out = [0.0] * int(total * _RATE)
    start, count = int(delay * _RATE), int(dur * _RATE)
    smooth = 0.0
    for i in range(count):
        if start + i >= len(out):
            break
        smooth = smooth * 0.7 + (random.random() * 2 - 1) * 0.3
        out[start + i] += smooth * vol * _env(i / _RATE, dur)
    return out


def _mix(*tracks):
    out = [0.0] * max(len(t) for t in tracks)
    for tr in tracks:
        for i, v in enumerate(tr):
            out[i] += v
    return out


def _music_loop():
    """8-second synthesised deep-space loop: Am - F - C - G pads with a
    slow bass pulse and a sparse starlight arpeggio. Quiet by design so
    SFX always cut through. Rendered once, looped on its own channel."""
    chords = ((55.00, (220.00, 261.63, 329.63)),    # A minor
              (43.65, (174.61, 220.00, 261.63)),    # F major
              (65.41, (196.00, 261.63, 329.63)),    # C major
              (49.00, (196.00, 246.94, 293.66)))    # G major
    seg = int(2.0 * _RATE)
    out = []
    for root, pad in chords:
        for i in range(seg):
            t = i / _RATE
            env = min(1.0, t / 0.45, (seg - i) / _RATE / 0.45)
            v = sum(math.sin(2 * math.pi * f * t) for f in pad) * 0.040
            v += math.sin(2 * math.pi * root * t) * 0.085 * (0.72 + 0.28 * math.sin(2 * math.pi * 0.5 * t))
            step = int(t * 2) % len(pad)
            local = (t * 2) % 1.0
            v += math.sin(2 * math.pi * pad[step] * 2 * local) * 0.045 * math.exp(-3.2 * local)
            out.append(v * max(0.0, env))
    return out


class SoundBank:
    def __init__(self):
        self.enabled = False
        self.sounds = {}
        self._last = {}
        self.music = None
        self._music_channel = None
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=_RATE, size=-16, channels=2, buffer=512)
            pygame.mixer.set_num_channels(16)
            self.sounds = self._build()
            self.music = _to_sound(_music_loop())
            self.enabled = True
        except Exception:
            self.sounds, self.enabled = {}, False

    def _build(self):
        s = {}
        s["move"] = _to_sound(_note(280, 0.07, "square", 0.20, slide_to=345))
        s["collect"] = _to_sound(_mix(_note(880, 0.08, vol=0.32, total=0.2),
                                      _note(1318, 0.12, vol=0.32, delay=0.07, total=0.2)))
        s["core"] = _to_sound(_mix(*[_note(f, 0.1, vol=0.3, delay=i * 0.06, total=0.36)
                                     for i, f in enumerate((659, 880, 1175, 1568))]))
        s["bank"] = _to_sound(_mix(*[_note(f, 0.16, vol=0.32, delay=i * 0.08, total=0.55)
                                     for i, f in enumerate((523, 659, 784, 1047))]))
        s["tractor"] = _to_sound(_note(140, 0.42, "sine", 0.3, slide_to=230))
        s["clear"] = _to_sound(_mix(_note(1200, 0.18, vol=0.3, slide_to=180),
                                    _noise(0.16, 0.2, total=0.18)))
        s["shield"] = _to_sound(_note(300, 0.3, "sine", 0.32, slide_to=1150))
        s["shield_hit"] = _to_sound(_mix(_note(210, 0.28, vol=0.42, slide_to=70),
                                         _noise(0.24, 0.34, total=0.28)))
        s["warn"] = _to_sound(_mix(_note(98, 0.2, "dark", 0.48, total=0.52),
                                   _note(98, 0.2, "dark", 0.48, delay=0.27, total=0.52),
                                   _note(147, 0.48, "dark", 0.1, total=0.52)))
        s["beam"] = _to_sound(_mix(_note(1500, 0.3, vol=0.38, slide_to=85),
                                   _noise(0.3, 0.3, total=0.34)))
        # hit (survivable) vs death (final): deliberately unalike
        s["hit"] = _to_sound(_mix(_note(420, 0.48, "square", 0.42, slide_to=52),
                                  _note(64, 0.4, vol=0.55, slide_to=38, total=0.52),
                                  _noise(0.22, 0.35, total=0.52)))
        s["explosion"] = _to_sound(_mix(_note(160, 0.55, vol=0.5, slide_to=38),
                                        _noise(0.55, 0.48, total=0.55)))
        s["death"] = _to_sound(_mix(
            _note(330, 0.85, "dark", 0.42, total=1.85),
            _note(262, 0.85, "dark", 0.42, delay=0.34, total=1.85),
            _note(196, 0.95, "dark", 0.44, delay=0.68, total=1.85),
            _note(131, 1.1, "dark", 0.48, delay=1.02, total=1.85),
            _note(49, 1.2, vol=0.55, delay=1.05, total=1.85),
            _noise(0.5, 0.1, delay=1.02, total=1.85)))
        s["win"] = _to_sound(_mix(*[_note(f, 0.2, vol=0.32, delay=i * 0.1, total=0.95)
                                    for i, f in enumerate((523, 659, 784, 1047, 1319))]))
        s["nearmiss"] = _to_sound(_note(1560, 0.09, "square", 0.18, slide_to=1900))
        s["denied"] = _to_sound(_note(150, 0.09, "square", 0.2))
        s["start"] = _to_sound(_mix(_note(659, 0.12, vol=0.34, total=0.3),
                                    _note(988, 0.18, vol=0.34, delay=0.1, total=0.3)))
        s["moth"] = _to_sound(_mix(_note(1180, 0.09, vol=0.2, total=0.24),
                                    _note(1480, 0.11, vol=0.2, delay=0.1, total=0.24)))
        s["powerup"] = _to_sound(_mix(*[_note(f, 0.11, "square", 0.16, delay=i * 0.055, total=0.42)
                                        for i, f in enumerate((523, 784, 1047, 1319, 1568))]))
        return s

    # ------------------------------------------------------- music loop
    def start_music(self):
        """Loop the atmosphere track on a reserved channel (play state)."""
        if not self.enabled or self.music is None:
            return
        try:
            if self._music_channel is None:
                self._music_channel = pygame.mixer.Channel(15)
            if not self._music_channel.get_busy():
                self._music_channel.play(self.music, loops=-1)
                self._music_channel.set_volume(0.55)
        except Exception:
            pass

    def stop_music(self):
        try:
            if self._music_channel is not None:
                self._music_channel.stop()
        except Exception:
            pass

    @property
    def music_playing(self):
        try:
            return bool(self._music_channel and self._music_channel.get_busy())
        except Exception:
            return False

    def play(self, name, min_interval=0.0):
        if not self.enabled or name not in self.sounds:
            return
        now = pygame.time.get_ticks() / 1000.0
        if now - self._last.get(name, -99.0) < min_interval:
            return
        self._last[name] = now
        try:
            self.sounds[name].play()
        except Exception:
            pass
