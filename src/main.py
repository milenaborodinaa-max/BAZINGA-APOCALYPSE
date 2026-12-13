import pygame

from .settings import SCREEN_WIDTH, SCREEN_HEIGHT, TITLE
from .game import Game


def main():
    print("MAIN STARTED")

    pygame.init()

    screen = pygame.display.set_mode(
        (SCREEN_WIDTH, SCREEN_HEIGHT)
    )

    pygame.display.set_caption(TITLE)

    game = Game(screen)
    print("GAME CREATED")

    game.run()

    pygame.quit()


if __name__ == "__main__":
    main()