"""
main.py — entry point for HUSH SIGNAL.
Run:  pip install pygame   then   python main.py
Everything tunable is in config.py; see FILES_TO_CHANGE.md for the map.
"""
import pygame

from config import FPS, HEIGHT, WIDTH
from controls import InputHandler
from game import Game
from graphics import get_font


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
    clock = pygame.time.Clock()
    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            else:
                game.handle_action(keys.handle_event(event))
        # continuous state polling: a held head gesture = a held key =
        # smooth free flight, with no key-repeat/release glitches
        game.set_held(keys.held_actions())
        game.update(dt)
        game.draw(screen)
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
