"""
controls.py — the ONLY file that reads the keyboard.

Exactly six keys, mapped for the live head-gesture demo (the organisers'
listener turns the gesture into a real key press for the focused window):
    Head up        -> Up arrow    (K_UP)
    Head down      -> Down arrow  (K_DOWN)
    Turn left      -> Left arrow  (K_LEFT)
    Turn right     -> Right arrow (K_RIGHT)
    Open mouth     -> Z           (K_z)      Hush Tractor / menu confirm
    Blink          -> Space       (K_SPACE)  Pulse shield (menus ignore it)

Two complementary reads, both stutter-proof under sustained gestures:
  * handle_event() — fresh-press action strings ("up", "z", ...).
    Used for taps/pulses and for Z/Space abilities and menu confirms.
  * held_actions() — continuous state polling via pygame.key.get_pressed().
    Holding a gesture holds the key, so the ship keeps flying for exactly
    as long as the gesture is held. A released arrow is "bridged" for
    INPUT_RELEASE_GRACE seconds, so a head that flickers across the
    detection threshold flies smoothly instead of stuttering.

To change what a key does, remap it here — nowhere else.
"""
import pygame

from config import INPUT_RELEASE_GRACE

_ARROWS = ((pygame.K_UP, "up"), (pygame.K_DOWN, "down"),
           (pygame.K_LEFT, "left"), (pygame.K_RIGHT, "right"))
_OPPOSITES = (("left", "right"), ("up", "down"))


class InputHandler:
    def __init__(self):
        self._last_seen = {}

    def handle_event(self, event):
        """Return an action string for a fresh key press, else None."""
        if event.type != pygame.KEYDOWN or getattr(event, "repeat", 0):
            return None
        for key, action in _ARROWS:
            if event.key == key:
                return action
        if event.key == pygame.K_z:
            return "z"
        if event.key == pygame.K_SPACE:
            return "space"
        return None

    def held_actions(self):
        """Arrow actions held RIGHT NOW (state polling), plus a short
        release grace so flickery gesture detection still flies smoothly."""
        pressed = pygame.key.get_pressed()
        now = pygame.time.get_ticks() / 1000.0
        down = set()
        held = set()
        for key, action in _ARROWS:
            if pressed[key]:
                self._last_seen[action] = now
                down.add(action)
                held.add(action)
            elif now - self._last_seen.get(action, -99.0) < INPUT_RELEASE_GRACE:
                held.add(action)
        for a, b in _OPPOSITES:     # a fresh press beats a lingering grace
            if a in held and b in held:
                if a in down and b not in down:
                    held.discard(b)
                elif b in down and a not in down:
                    held.discard(a)
                else:
                    held.discard(a)     # both physically down -> they cancel
                    held.discard(b)
        return held
