
import pygame
from pathlib import Path


class Obstacle:
    stone_image = None
    stone2_image = None
    platform_image = None
    spikes_image = None
    platform_cache = {}

    electric_images = []
    electric_frame_duration = 150

    stone_size = 70

    PLATFORM_HEIGHT_MULTIPLIER = 1.15
    PLATFORM_RAISE = 100
    PLATFORM_TEXTURE_OFFSET_Y = 20
    SPIKES_SINK = 12

    def __init__(
        self,
        x,
        y,
        width,
        height,
        kind="crate",
        hp=3
    ):
        self.rect = pygame.Rect(x, y, width, height)

        self.spike_draw_image = None
        self.spike_draw_rect = None

        if kind == "platform":
            self.rect.y -= self.PLATFORM_RAISE
            self.rect.height = int(
                height * self.PLATFORM_HEIGHT_MULTIPLIER
            )

        self.kind = kind
        self.hp = hp
        self.max_hp = hp
        self.alive = True

        self.electric_start_time = pygame.time.get_ticks()

        self.destructible = kind in (
            "crate",
            "barrel",
            "barrier"
        )

        self.is_hazard = kind in (
            "spikes",
            "electric"
        )

        environment_folder = (
            Path(__file__).resolve().parent.parent
            / "assets"
            / "images"
            / "environment"
        )

        if Obstacle.stone_image is None:
            image_path = environment_folder / "cobblestone.png"

            try:
                Obstacle.stone_image = pygame.image.load(
                    str(image_path)
                ).convert_alpha()

                Obstacle.stone_image = pygame.transform.scale(
                    Obstacle.stone_image,
                    (Obstacle.stone_size, Obstacle.stone_size)
                )
            except (pygame.error, FileNotFoundError):
                Obstacle.stone_image = False

        if Obstacle.stone2_image is None:
            image_path = environment_folder / "stone2.png"

            try:
                Obstacle.stone2_image = pygame.image.load(
                    str(image_path)
                ).convert_alpha()

                Obstacle.stone2_image = pygame.transform.scale(
                    Obstacle.stone2_image,
                    (Obstacle.stone_size, Obstacle.stone_size)
                )
            except (pygame.error, FileNotFoundError):
                Obstacle.stone2_image = False

        if Obstacle.platform_image is None:
            image_path = environment_folder / "platform.png"

            try:
                image = pygame.image.load(
                    str(image_path)
                ).convert_alpha()

                bounds = image.get_bounding_rect(min_alpha=1)

                if bounds.width > 0 and bounds.height > 0:
                    image = image.subsurface(bounds).copy()

                Obstacle.platform_image = image

            except (pygame.error, FileNotFoundError):
                Obstacle.platform_image = False

        if Obstacle.spikes_image is None:
            image_path = environment_folder / "spikes.png"

            try:
                image = pygame.image.load(
                    str(image_path)
                ).convert_alpha()

                bounds = image.get_bounding_rect(min_alpha=1)

                if bounds.width > 0 and bounds.height > 0:
                    image = image.subsurface(bounds).copy()

                Obstacle.spikes_image = image

            except (pygame.error, FileNotFoundError):
                Obstacle.spikes_image = False

        if kind == "spikes" and Obstacle.spikes_image:
            original = Obstacle.spikes_image

            target_width = width
            target_height = max(
                1,
                round(
                    original.get_height()
                    * target_width
                    / original.get_width()
                )
            )

            self.spike_draw_image = pygame.transform.scale(
                original,
                (target_width, target_height)
            )

            self.spike_draw_rect = self.spike_draw_image.get_rect()

            self.spike_draw_rect.x = x
            self.spike_draw_rect.bottom = (
                self.rect.bottom + self.SPIKES_SINK
            )

        if not Obstacle.electric_images:
            Obstacle.load_electric_images(environment_folder)

    @classmethod
    def load_electric_images(cls, folder):
        cls.electric_images = []

        for filename in ("electric1.png", "electric2.png"):
            image_path = folder / filename

            try:
                image = pygame.image.load(
                    str(image_path)
                ).convert_alpha()

                bounds = image.get_bounding_rect(min_alpha=1)

                if bounds.width > 0 and bounds.height > 0:
                    image = image.subsurface(bounds).copy()

                cls.electric_images.append(image)

            except (pygame.error, FileNotFoundError):
                pass

    def take_damage(self, damage):
        if not self.destructible or not self.alive:
            return

        self.hp -= damage

        if self.hp <= 0:
            self.hp = 0
            self.alive = False

    def draw_stone(self, screen, x, y):
        if Obstacle.stone_image:
            screen.blit(Obstacle.stone_image, (x, y))
        else:
            pygame.draw.rect(
                screen,
                (105, 110, 115),
                (x, y, 70, 70)
            )

    def draw_stone2(self, screen, x, y):
        if Obstacle.stone2_image:
            screen.blit(Obstacle.stone2_image, (x, y))
        else:
            pygame.draw.rect(
                screen,
                (90, 100, 115),
                (x, y, 70, 70)
            )

    def draw_platform(self, screen, rect):
        if not Obstacle.platform_image:
            return

        size = (rect.width, rect.height)

        if size not in Obstacle.platform_cache:
            Obstacle.platform_cache[size] = (
                pygame.transform.scale(
                    Obstacle.platform_image,
                    size
                )
            )

        texture_y = (
            rect.y - self.PLATFORM_TEXTURE_OFFSET_Y
        )

        screen.blit(
            Obstacle.platform_cache[size],
            (rect.x, texture_y)
        )

    def draw_electric(self, screen, rect):
        if Obstacle.electric_images:
            now = pygame.time.get_ticks()

            frame = (
                now // Obstacle.electric_frame_duration
            ) % len(Obstacle.electric_images)

            image = Obstacle.electric_images[frame]

            target_height = 45
            target_width = int(
                image.get_width() * target_height / image.get_height()
            )

            scaled_image = pygame.transform.scale(
                image,
                (target_width, target_height)
            )

            image_rect = scaled_image.get_rect(
                midbottom=(rect.centerx, rect.bottom + 5)
            )

            screen.blit(scaled_image, image_rect)

        else:
            pygame.draw.rect(
                screen,
                (35, 45, 65),
                rect
            )

            pygame.draw.rect(
                screen,
                (60, 150, 210),
                rect,
                2
            )

    def draw_health(self, screen, camera_x):
        if not self.destructible or self.hp >= self.max_hp:
            return

        width = 36
        height = 4

        x = self.rect.centerx - camera_x - width // 2
        y = self.rect.top - 9

        pygame.draw.rect(
            screen,
            (30, 30, 30),
            (x, y, width, height)
        )

        pygame.draw.rect(
            screen,
            (220, 65, 55),
            (
                x,
                y,
                int(width * max(0, self.hp) / self.max_hp),
                height
            )
        )

    def draw(self, screen, camera_x):
        if not self.alive:
            return

        x = self.rect.x - camera_x
        y = self.rect.y

        rect = pygame.Rect(
            x,
            y,
            self.rect.width,
            self.rect.height
        )

        if self.kind in ("crate", "barrel", "barrier"):
            tile_size = Obstacle.stone_size

            for tile_x in range(0, rect.width, tile_size):
                for tile_y in range(0, rect.height, tile_size):
                    self.draw_stone(
                        screen,
                        x + tile_x,
                        y + tile_y
                    )

        elif self.kind == "stone2":
            tile_size = Obstacle.stone_size

            for tile_x in range(0, rect.width, tile_size):
                for tile_y in range(0, rect.height, tile_size):
                    self.draw_stone2(
                        screen,
                        x + tile_x,
                        y + tile_y
                    )

        elif self.kind == "platform":
            self.draw_platform(screen, rect)

        elif self.kind == "spikes":
            if self.spike_draw_image:
                screen.blit(
                    self.spike_draw_image,
                    (
                        self.spike_draw_rect.x - camera_x,
                        self.spike_draw_rect.y
                    )
                )

            else:
                pygame.draw.rect(
                    screen,
                    (65, 65, 75),
                    (x, rect.bottom - 6, rect.width, 6)
                )

                spike_count = max(1, rect.width // 14)

                for i in range(spike_count):
                    spike_x = x + i * 14

                    pygame.draw.polygon(
                        screen,
                        (175, 185, 195),
                        [
                            (spike_x, rect.bottom - 6),
                            (spike_x + 7, y),
                            (spike_x + 14, rect.bottom - 6)
                        ]
                    )

                    pygame.draw.polygon(
                        screen,
                        (90, 100, 110),
                        [
                            (spike_x, rect.bottom - 6),
                            (spike_x + 7, y),
                            (spike_x + 7, rect.bottom - 6)
                        ]
                    )

        elif self.kind == "electric":
            self.draw_electric(screen, rect)

        self.draw_health(screen, camera_x)
