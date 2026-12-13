
import math
from pathlib import Path

import pygame


class PortalFragment:
    IMAGE_SIZE = 52
    _images = {}

    def __init__(self, x, y, number):
        self.rect = pygame.Rect(x, y, 26, 32)
        self.number = number
        self.alive = True

        self.float_offset = 0
        self.float_direction = 1
        self.glow_time = 0

        self.image = self.load_image(number)

    @classmethod
    def load_image(cls, number):
        if number not in cls._images:
            project_dir = Path(__file__).resolve().parent.parent

            image_path = (
                project_dir
                / "assets"
                / "images"
                / "crystals"
                / f"gem{number}.png"
            )

            try:
                image = pygame.image.load(
                    str(image_path)
                ).convert_alpha()

                image = pygame.transform.smoothscale(
                    image,
                    (cls.IMAGE_SIZE, cls.IMAGE_SIZE)
                )

                cls._images[number] = image

            except (FileNotFoundError, pygame.error):
                cls._images[number] = None

        return cls._images[number]

    def update(self):
        self.float_offset += 0.3 * self.float_direction
        self.glow_time += 0.08

        if self.float_offset > 5:
            self.float_direction = -1
        elif self.float_offset < -5:
            self.float_direction = 1

    def collect(self, character):
        if self.alive and self.rect.colliderect(character.rect):
            self.alive = False
            return True

        return False

    def draw(self, screen, camera_x):
        if not self.alive:
            return

        x = self.rect.centerx - camera_x
        y = self.rect.centery + int(self.float_offset)

        pulse = (math.sin(self.glow_time) + 1) / 2

        radius = 25 + int(pulse * 7)

        glow_size = radius * 2 + 4

        glow = pygame.Surface(
            (glow_size, glow_size),
            pygame.SRCALPHA
        )

        pygame.draw.circle(
            glow,
            (100, 180, 255, 45 + int(pulse * 35)),
            (glow_size // 2, glow_size // 2),
            radius
        )

        screen.blit(
            glow,
            (x - glow_size // 2, y - glow_size // 2)
        )

        if self.image:
            image_rect = self.image.get_rect(
                center=(x, y)
            )

            screen.blit(self.image, image_rect)

        else:
            points = [
                (x, y - 17),
                (x + 12, y - 5),
                (x + 8, y + 11),
                (x, y + 17),
                (x - 8, y + 11),
                (x - 12, y - 5)
            ]

            pygame.draw.polygon(
                screen,
                (65, 175, 255),
                points
            )
