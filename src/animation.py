
import pygame


class Animation:
    def __init__(self, idle_path, frame_paths, frame_speed=160, sprite_height=76):
        self.idle_image = pygame.image.load(
            str(idle_path)
        ).convert_alpha()

        self.frames = [
            pygame.image.load(str(path)).convert_alpha()
            for path in frame_paths
        ]

        self.sprite_height = sprite_height

        self.idle_image = self.scale_image(self.idle_image)

        self.frames = [
            self.scale_image(frame)
            for frame in self.frames
        ]

        self.frame_speed = frame_speed
        self.current_frame = 0
        self.last_update = pygame.time.get_ticks()

    def scale_image(self, image):
        bounds = image.get_bounding_rect(min_alpha=1)

        if bounds.width > 0 and bounds.height > 0:
            image = image.subsurface(bounds).copy()

        width = int(
            image.get_width() * self.sprite_height / image.get_height()
        )

        return pygame.transform.smoothscale(
            image,
            (width, self.sprite_height)
        )

    def update(self, moving):
        if not moving:
            self.current_frame = 0
            self.last_update = pygame.time.get_ticks()
            return

        now = pygame.time.get_ticks()

        if now - self.last_update >= self.frame_speed:
            self.current_frame = (
                self.current_frame + 1
            ) % len(self.frames)

            self.last_update = now

    def get_image(self, moving):
        if moving and self.frames:
            return self.frames[self.current_frame]

        return self.idle_image

