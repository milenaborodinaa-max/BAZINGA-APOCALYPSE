
import pygame

from .settings import (
    ENEMY_WIDTH,
    ENEMY_HEIGHT,
    ENEMY_SPEED,
    ENEMY_MAX_HP,
    ENEMY_ATTACK_DISTANCE,
    ENEMY_ATTACK_COOLDOWN,
    GROUND_Y,
    GRAVITY,
    MAX_FALL_SPEED,
    IMAGES_DIR
)


class Enemy:
    def __init__(self, x, y=None):
        if y is None:
            y = GROUND_Y - ENEMY_HEIGHT

        self.rect = pygame.Rect(
            x,
            y,
            ENEMY_WIDTH,
            ENEMY_HEIGHT
        )

        self.hp = ENEMY_MAX_HP
        self.max_hp = ENEMY_MAX_HP
        self.last_attack = 0
        self.alive = True

        self.velocity_y = 0
        self.on_ground = False
        self.jump_speed = -12
        self.last_jump = -1000
        self.jump_cooldown = 650

        image_path = IMAGES_DIR / "enemies" / "enemies.png"
        self.image = None

        try:
            original_image = pygame.image.load(
                str(image_path)
            ).convert_alpha()

            self.image = pygame.transform.smoothscale(
                original_image,
                (ENEMY_WIDTH, ENEMY_HEIGHT)
            )

        except (pygame.error, FileNotFoundError):
            self.image = None

    def jump(self, now):
        if (
            self.on_ground
            and now - self.last_jump >= self.jump_cooldown
        ):
            self.velocity_y = self.jump_speed
            self.on_ground = False
            self.last_jump = now

    def update(self, player, now, companions=None, obstacles=None):
        if not self.alive:
            return

        if companions is None:
            companions = []

        if obstacles is None:
            obstacles = []

        targets = [player]

        targets.extend(
            companion for companion in companions
            if companion.hp > 0
        )

        target = min(
            targets,
            key=lambda character: abs(
                character.rect.centerx - self.rect.centerx
            )
        )

        dx = target.rect.centerx - self.rect.centerx
        dy = target.rect.bottom - self.rect.bottom

        move_x = 0

        if abs(dx) > 5:
            move_x = ENEMY_SPEED
            move_x = move_x if dx > 0 else -move_x

        next_rect = self.rect.copy()
        next_rect.x += int(move_x)

        blocked = False

        for obstacle in obstacles:
            if not obstacle.alive or obstacle.is_hazard:
                continue

            if obstacle.kind == "platform":
                continue

            if next_rect.colliderect(obstacle.rect):
                blocked = True
                break

        if blocked:
            self.jump(now)

        elif move_x != 0:
            self.rect.x += int(move_x)

        if (
            self.on_ground
            and dy < -25
            and abs(dx) < 260
        ):
            self.jump(now)

        old_rect = self.rect.copy()

        self.velocity_y += GRAVITY
        self.velocity_y = min(
            self.velocity_y,
            MAX_FALL_SPEED
        )

        self.rect.y += int(self.velocity_y)
        self.on_ground = False

        if self.rect.bottom >= GROUND_Y:
            self.rect.bottom = GROUND_Y
            self.velocity_y = 0
            self.on_ground = True

        for obstacle in obstacles:
            if not obstacle.alive or obstacle.is_hazard:
                continue

            rect = obstacle.rect

            if not self.rect.colliderect(rect):
                continue

            if (
                self.velocity_y >= 0
                and old_rect.bottom <= rect.top
                and self.rect.bottom >= rect.top
            ):
                self.rect.bottom = rect.top
                self.velocity_y = 0
                self.on_ground = True

            elif (
                self.velocity_y < 0
                and old_rect.top >= rect.bottom
            ):
                self.rect.top = rect.bottom
                self.velocity_y = 0

        distance = abs(
            self.rect.centerx - target.rect.centerx
        )

        vertical_distance = abs(
            self.rect.centery - target.rect.centery
        )

        if (
            distance < ENEMY_ATTACK_DISTANCE
            and vertical_distance < ENEMY_HEIGHT
        ):
            if now - self.last_attack >= ENEMY_ATTACK_COOLDOWN:
                target.take_damage(1, now)
                self.last_attack = now

    def take_damage(self, damage):
        if not self.alive:
            return

        self.hp -= damage

        if self.hp <= 0:
            self.hp = 0
            self.alive = False

    def draw_health(self, screen, x, y):
        width = 42
        height = 5
        health_y = y - 12
        health_x = x + (ENEMY_WIDTH - width) // 2

        pygame.draw.rect(
            screen,
            (30, 30, 30),
            (health_x, health_y, width, height)
        )

        pygame.draw.rect(
            screen,
            (220, 55, 55),
            (
                health_x,
                health_y,
                int(width * self.hp / self.max_hp),
                height
            )
        )

    def draw(self, screen, camera_x):
        if not self.alive:
            return

        x = self.rect.x - camera_x
        y = self.rect.y

        if self.image:
            screen.blit(self.image, (x, y))
        else:
            pygame.draw.rect(
                screen,
                (95, 220, 150),
                (x, y, ENEMY_WIDTH, ENEMY_HEIGHT)
            )

        self.draw_health(screen, x, y)
