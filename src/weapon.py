import pygame
from pathlib import Path

from .settings import (
    PLAYER_ATTACK_RANGE,
    PLAYER_ATTACK_COOLDOWN,
    PLAYER_ATTACK_DAMAGE
)


class Weapon:
    def __init__(self):
        self.last_shot = -PLAYER_ATTACK_COOLDOWN
        self.beams = []
        self.beam_duration = 180
        self.frame_duration = 60

        self.weapon_folder = (
            Path(__file__).resolve().parent.parent
            / "assets"
            / "images"
            / "weapon"
        )

        self.gun_image = self.load_image(
            "phgun.png", 62, 42, False
        )

        self.shot_frames = [
            self.load_image("shot1.png", 150, 65),
            self.load_image("shot2.png", 150, 65)
        ]

    def load_image(self, filename, width, height, crop=True):
        try:
            image = pygame.image.load(
                str(self.weapon_folder / filename)
            ).convert_alpha()

            if crop:
                bounds = image.get_bounding_rect()

                if bounds.width > 0 and bounds.height > 0:
                    image = image.subsurface(bounds).copy()

            scale = min(
                width / image.get_width(),
                height / image.get_height()
            )

            new_size = (
                max(1, int(image.get_width() * scale)),
                max(1, int(image.get_height() * scale))
            )

            if crop:
                return pygame.transform.scale(image, new_size)

            return pygame.transform.smoothscale(image, new_size)

        except (pygame.error, FileNotFoundError):
            print(f"Не удалось загрузить {filename}")
            return None

    def shoot(self, player, enemies, now, obstacles=None):
        if now - self.last_shot < PLAYER_ATTACK_COOLDOWN:
            return False

        self.last_shot = now

        start_x = (
            player.rect.right
            if player.direction == 1
            else player.rect.left
        )

        end_x = (
            start_x + PLAYER_ATTACK_RANGE
            if player.direction == 1
            else start_x - PLAYER_ATTACK_RANGE
        )

        beam_y = player.rect.y + 28

        beam_rect = pygame.Rect(
            min(start_x, end_x),
            beam_y - 8,
            PLAYER_ATTACK_RANGE,
            16
        )

        self.beams.append({
            "start": (start_x, beam_y),
            "end": (end_x, beam_y),
            "direction": player.direction,
            "time": now
        })

        for enemy in enemies:
            if enemy.alive and beam_rect.colliderect(enemy.rect):
                enemy.take_damage(PLAYER_ATTACK_DAMAGE)

        if obstacles:
            for obstacle in obstacles:
                if (
                    obstacle.alive
                    and obstacle.destructible
                    and beam_rect.colliderect(obstacle.rect)
                ):
                    obstacle.take_damage(1)

        return True

    def update(self, now):
        self.beams = [
            beam for beam in self.beams
            if now - beam["time"] < self.beam_duration
        ]

    def draw(self, screen, camera_x, now):
        for beam in self.beams:
            elapsed = now - beam["time"]

            if elapsed >= self.beam_duration:
                continue

            frame_index = (
                elapsed // self.frame_duration
            ) % 2

            image = self.shot_frames[frame_index]

            if image is None:
                continue

            direction = beam["direction"]

            if direction == -1:
                image = pygame.transform.flip(
                    image, True, False
                )

            progress = elapsed / self.beam_duration

            start_x, start_y = beam["start"]
            end_x = beam["end"][0]

            x = start_x + (end_x - start_x) * progress

            x -= camera_x
            y = start_y - image.get_height() // 2

            if direction == -1:
                x -= image.get_width()

            screen.blit(image, (int(x), int(y)))

    def draw_gun(self, screen, player, camera_x):
        if self.gun_image is None:
            return

        gun_image = self.gun_image

        if player.direction == -1:
            gun_image = pygame.transform.flip(
                gun_image, True, False
            )

        gun_width = gun_image.get_width()

        gun_x = (
            player.rect.centerx
            - camera_x
            - gun_width // 2
            + player.direction * 28
        )

        gun_y = player.rect.y + 8

        screen.blit(gun_image, (gun_x, gun_y))