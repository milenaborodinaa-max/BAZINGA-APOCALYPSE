
from .settings import SCREEN_WIDTH, WORLD_WIDTH


class Camera:
    def __init__(self):
        self.offset = 0

    def update(self, player):
        target = player.rect.centerx - SCREEN_WIDTH // 2

        self.offset = max(
            0,
            min(target, WORLD_WIDTH - SCREEN_WIDTH)
        )
