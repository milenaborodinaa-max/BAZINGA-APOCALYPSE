
import pygame
from pathlib import Path


class HealthPickup:
    image = None

    def __init__(self, x, y):
        if HealthPickup.image is None:
            image_path = (
                Path(__file__).resolve().parent.parent
                / "assets"
                / "images"
                / "apt"
                / "apt.png"
            )

            HealthPickup.image = pygame.image.load(
                str(image_path)
            ).convert_alpha()

        self.image = pygame.transform.scale(
            HealthPickup.image,
            (40, 40)
        )

        self.rect = pygame.Rect(x, y, 40, 40)
        self.amount = 2
        self.alive = True
        self.float_offset = 0
        self.float_direction = 1

    def collect(self, character):
        if not self.alive:
            return False

        if character.hp >= character.max_hp:
            return False

        if self.rect.colliderect(character.rect):
            character.hp = min(
                character.max_hp,
                character.hp + self.amount
            )
            self.alive = False
            return True

        return False

    def update(self, player):
        self.float_offset += 0.3 * self.float_direction

        if self.float_offset > 4:
            self.float_direction = -1
        elif self.float_offset < -4:
            self.float_direction = 1

        self.collect(player)

    def draw(self, screen, camera_x):
        if not self.alive:
            return

        x = self.rect.x - camera_x
        y = self.rect.y + int(self.float_offset)

        screen.blit(self.image, (x, y))
