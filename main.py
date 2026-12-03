"""
main.py — entry point for HUSH SIGNAL.
Run:  pip install pygame   then   python main.py

FACE CONTROL: by default the game opens your laptop camera itself
(head = arrows, open mouth = Z, blink = Space). One-time setup:
    pip install pygame opencv-python "mediapipe==0.10.14"
If the camera cannot start, the reason is printed in the terminal AND shown
on screen (bottom-left), and the keyboard keeps working.

DEMO DAY: if the organisers' listener is running, start the game with
    python main.py --no-camera
so two programs never fight over one webcam (the listener presses real keys).
Everything tunable is in config.py.
"""
import sys

import pygame

from config import CAMERA_PREVIEW, FPS, HEIGHT, WIDTH
from controls import InputHandler
from face_controls import FaceGestureController
from game import Game
from graphics import get_font

USE_BUILTIN_CAMERA = "--no-camera" not in sys.argv

_FOCUS_LOST = getattr(pygame, "WINDOWFOCUSLOST", None)
_FOCUS_GAINED = getattr(pygame, "WINDOWFOCUSGAINED", None)


def main():
    pygame.init()
    pygame.display.set_caption("HUSH SIGNAL - Team Prajju")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    screen.fill((4, 18, 12))
    try:
        label = get_font("body", 28).render("Entering the Hollow...", True, (214, 246, 222))
        screen.blit(label, label.get_rect(center=(WIDTH // 2, HEIGHT // 2)))
        pygame.display.flip()
    except Exception:
        pass

    game = Game(screen)
    keys = InputHandler()
    face = FaceGestureController()
    if USE_BUILTIN_CAMERA:
        face.start()           # background thread; keyboard works regardless
        print("Opening your camera for face control... (use --no-camera if the organisers' listener is running)")
    else:
        print("Camera left to the organisers' listener (--no-camera). Keep this window focused.")
    last_status = None
    clock = pygame.time.Clock()
    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif _FOCUS_LOST is not None and event.type == _FOCUS_LOST:
                game.set_focus(False)
            elif _FOCUS_GAINED is not None and event.type == _FOCUS_GAINED:
                game.set_focus(True)
            else:
                game.handle_action(keys.handle_event(event))
        # built-in camera presses (mouth = Z, blink = Space) act like key presses
        for action in face.pop_actions():
            game.handle_action(action)
        # continuous state polling: held keys (real, or injected by the
        # listener) OR a held built-in gesture both steer the ship
        game.set_held(keys.held_actions() | face.held_actions())
        game.update(dt)
        game.draw(screen)
        if USE_BUILTIN_CAMERA:
            if face.status != last_status:          # tell the terminal WHY, once
                last_status = face.status
                print("Camera status:", face.status)
            if CAMERA_PREVIEW:
                _draw_face_preview(screen, face)
        pygame.display.flip()
    face.stop()
    pygame.quit()


def _draw_face_preview(screen, face):
    surf = face.preview_surface()
    if surf is None:                                 # camera not (yet) running: say why
        _draw_camera_notice(screen, face)
        return
    x, y = 16, HEIGHT - surf.get_height() - 88
    pygame.draw.rect(screen, (4, 14, 24), (x - 3, y - 19, surf.get_width() + 6, surf.get_height() + 24))
    screen.blit(surf, (x, y))
    border = (64, 255, 170) if face.face_seen else (110, 130, 120)
    pygame.draw.rect(screen, border, (x - 2, y - 2, surf.get_width() + 4, surf.get_height() + 4), 2)
    held = face.held_actions()
    label = "FACE: " + (",".join(sorted(held)).upper() if held else face.status.upper()[:26])
    text = get_font("body", 13).render(label, True, (190, 240, 210))
    screen.blit(text, (x, y - 17))


def _camera_fix_hint(status):
    if "opencv" in status:
        return 'Fix: pip install opencv-python'
    if "mediapipe" in status:
        return 'Fix: pip install "mediapipe==0.10.14"'
    if "no webcam" in status:
        return "Fix: close apps using the camera (Zoom/Teams/listener) or allow camera access"
    return ""


def _draw_camera_notice(screen, face):
    status = face.status.upper()
    hint = _camera_fix_hint(face.status)
    y = HEIGHT - 118
    pygame.draw.rect(screen, (4, 14, 24), (12, y - 6, 620, 46 if hint else 28), border_radius=6)
    screen.blit(get_font("body", 15).render("CAMERA: " + status, True, (255, 196, 92)), (20, y))
    if hint:
        screen.blit(get_font("body", 15).render(hint, True, (190, 240, 210)), (20, y + 20))


if __name__ == "__main__":
    main()
