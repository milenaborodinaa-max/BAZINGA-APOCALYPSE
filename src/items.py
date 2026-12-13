
import pygame


class MissionItem:
    def __init__(self, x, y, name, color):
        self.name = name
        self.color = color
        self.rect = pygame.Rect(x, y, 30, 30)
        self.collected = False

    def draw(self, screen, camera_x):
        if self.collected:
            return

        x = self.rect.x - camera_x
        y = self.rect.y

        pygame.draw.rect(
            screen,
            self.color,
            (x, y, 30, 30),
            border_radius=6
        )

        pygame.draw.rect(
            screen,
            (255, 255, 255),
            (x + 8, y + 8, 14, 14),
            2
        )
