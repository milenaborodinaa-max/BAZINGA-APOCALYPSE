
import pygame

from .settings import (
    PLAYER_WIDTH,
    PLAYER_HEIGHT,
    PLAYER_SPEED,
    PLAYER_JUMP_SPEED,
    GRAVITY,
    MAX_FALL_SPEED,
    PLAYER_MAX_HP,
    PLAYER_INVULNERABLE_TIME,
    WORLD_WIDTH,
    IMAGES_DIR
)

from .animation import Animation


class Player:
    def __init__(self, x, y):
        self.rect = pygame.Rect(
            x, y, PLAYER_WIDTH, PLAYER_HEIGHT
        )

        self.hp = PLAYER_MAX_HP
        self.max_hp = PLAYER_MAX_HP
        self.velocity_y = 0
        self.on_ground = False
        self.direction = 1
        self.last_damage = 0
        self.moving = False
        self.jumped_this_frame = False

        self.jump_buffer_time = 180
        self.coyote_time = 120
        self.jump_buffer_until = 0
        self.coyote_until = 0

        leonard_dir = IMAGES_DIR / "leonard"

        self.animation = Animation(
            leonard_dir / "lnerd.idle.png",
            [
                leonard_dir / "lnerd.walk1.png",
                leonard_dir / "lnerd.walk2.png"
            ],
            frame_speed=160,
            sprite_height=76
        )

    def update(self, keys):
        now = pygame.time.get_ticks()
        self.jumped_this_frame = False

        dx = 0

        if keys[pygame.K_a]:
            dx = -PLAYER_SPEED
            self.direction = -1

        if keys[pygame.K_d]:
            dx = PLAYER_SPEED
            self.direction = 1

        self.moving = dx != 0

        self.rect.x += dx

        self.rect.x = max(
            0,
            min(self.rect.x, WORLD_WIDTH - PLAYER_WIDTH)
        )

        if self.on_ground:
            self.coyote_until = now + self.coyote_time

        can_jump = (
            self.on_ground
            or now <= self.coyote_until
        )

        if (
            self.jump_buffer_until > 0
            and now <= self.jump_buffer_until
        ):
            if can_jump:
                self.velocity_y = PLAYER_JUMP_SPEED
                self.on_ground = False
                self.jump_buffer_until = 0
                self.coyote_until = 0
                self.jumped_this_frame = True

        elif now > self.jump_buffer_until:
            self.jump_buffer_until = 0

        self.velocity_y += GRAVITY
        self.velocity_y = min(
            self.velocity_y,
            MAX_FALL_SPEED
        )

        self.rect.y += int(self.velocity_y)

        self.animation.update(self.moving)

    def jump(self):
        self.jump_buffer_until = (
            pygame.time.get_ticks() + self.jump_buffer_time
        )

    def take_damage(self, damage, now):
        if now - self.last_damage < PLAYER_INVULNERABLE_TIME:
            return

        self.hp = max(0, self.hp - damage)
        self.last_damage = now

    def draw_health(self, screen, camera_x):
        width = 36
        height = 4

        x = self.rect.centerx - camera_x - width // 2
        y = self.rect.top - 24

        pygame.draw.rect(
            screen,
            (30, 30, 30),
            (x, y, width, height)
        )

        pygame.draw.rect(
            screen,
            (65, 205, 90),
            (
                x,
                y,
                int(width * self.hp / self.max_hp),
                height
            )
        )

    def draw(self, screen, camera_x):
        now = pygame.time.get_ticks()

        if now - self.last_damage < PLAYER_INVULNERABLE_TIME:
            if now % 200 < 100:
                return

        image = self.animation.get_image(self.moving)

        if self.direction == -1:
            image = pygame.transform.flip(
                image, True, False
            )

        x = (
            self.rect.centerx
            - camera_x
            - image.get_width() // 2
        )

        y = self.rect.bottom - image.get_height()

        screen.blit(image, (x, y))
        self.draw_health(screen, camera_x)
