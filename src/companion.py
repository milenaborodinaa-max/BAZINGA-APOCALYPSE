
import pygame
from pathlib import Path

from .settings import (
    GROUND_Y,
    WORLD_WIDTH,
    PLAYER_INVULNERABLE_TIME,
    GRAVITY,
    MAX_FALL_SPEED
)
from .animation import Animation


class Companion:
    def __init__(self, x, name, color, index):
        self.name = name
        self.color = color
        self.index = index

        self.rect = pygame.Rect(x, GROUND_Y - 62, 42, 62)

        self.speed = 3
        self.catchup_speed = 6
        self.direction = 1
        self.moving = False

        self.hp = 5
        self.max_hp = 5
        self.last_damage = 0

        self.last_regen = pygame.time.get_ticks()
        self.regen_interval = 3000

        self.velocity_y = 0
        self.on_ground = True
        self.jump_speed = -13
        self.last_jump = -1000
        self.jump_cooldown = 350

        self.teleport_distance = 420

        self.last_attack = 0
        self.attack_cooldown = 850 if index == 1 else 1050
        self.attack_range = 300
        self.attack_target = None
        self.attack_effect_until = 0

        self.animation = None

        base_dir = Path(__file__).resolve().parent.parent
        images_dir = base_dir / "assets" / "images"

        if name.lower() == "пенни":
            penny_dir = images_dir / "penny"

            self.animation = Animation(
                penny_dir / "penny.idle.png",
                [
                    penny_dir / "penny.walk1.png",
                    penny_dir / "penny.walk2.png"
                ],
                frame_speed=160,
                sprite_height=76
            )

        elif name.lower() in ("шэлдон", "шелдон", "sheldon"):
            sheldon_dir = images_dir / "sheldon"

            self.animation = Animation(
                sheldon_dir / "sheldon.idle.png",
                [
                    sheldon_dir / "sheldon.walk1.png",
                    sheldon_dir / "sheldon.walk2.png"
                ],
                frame_speed=160,
                sprite_height=76
            )

    def take_damage(self, damage, now):
        if now - self.last_damage < PLAYER_INVULNERABLE_TIME:
            return

        self.hp = max(1, self.hp - damage)
        self.last_damage = now

    def regenerate(self, now):
        if self.hp < self.max_hp:
            if now - self.last_regen >= self.regen_interval:
                self.hp = min(self.max_hp, self.hp + 1)
                self.last_regen = now

    def jump(self, now):
        if (
            self.on_ground
            and now - self.last_jump >= self.jump_cooldown
        ):
            self.velocity_y = self.jump_speed
            self.on_ground = False
            self.last_jump = now

    def find_pickup(self, pickups):
        available = [
            pickup for pickup in pickups
            if pickup.alive
        ]

        if not available or self.hp >= self.max_hp:
            return None

        return min(
            available,
            key=lambda pickup: abs(
                pickup.rect.centerx - self.rect.centerx
            )
        )

    def teleport_to_player(self, player, obstacles):
        distance = abs(
            player.rect.centerx - self.rect.centerx
        )

        if distance <= self.teleport_distance:
            return

        if player.rect.centerx > self.rect.centerx:
            self.direction = 1
            positions = [
                player.rect.left - self.rect.width - 25,
                player.rect.right + 25,
                player.rect.left - self.rect.width - 65,
                player.rect.right + 65
            ]
        else:
            self.direction = -1
            positions = [
                player.rect.right + 25,
                player.rect.left - self.rect.width - 25,
                player.rect.right + 65,
                player.rect.left - self.rect.width - 65
            ]

        target_y = player.rect.bottom - self.rect.height

        for x in positions:
            candidate = pygame.Rect(
                max(0, min(x, WORLD_WIDTH - self.rect.width)),
                target_y,
                self.rect.width,
                self.rect.height
            )

            blocked = False

            if candidate.colliderect(player.rect):
                blocked = True

            for obstacle in obstacles:
                if not obstacle.alive:
                    continue

                if candidate.colliderect(obstacle.rect):
                    blocked = True
                    break

            if not blocked:
                self.rect = candidate
                self.velocity_y = getattr(player, "velocity_y", 0)
                self.on_ground = False
                self.moving = False
                return

        self.rect.x = max(
            0,
            min(
                player.rect.centerx - self.rect.width // 2,
                WORLD_WIDTH - self.rect.width
            )
        )

        self.rect.bottom = GROUND_Y
        self.velocity_y = 0
        self.on_ground = True
        self.moving = False

    def get_player_platform(self, player, obstacles):
        for obstacle in obstacles:
            if not obstacle.alive or obstacle.kind != "platform":
                continue

            if (
                abs(player.rect.bottom - obstacle.rect.top) <= 12
                and player.rect.right > obstacle.rect.left
                and player.rect.left < obstacle.rect.right
            ):
                return obstacle

        return None

    def update_movement(self, player, obstacles, now, pickups=None):
        if pickups is None:
            pickups = []

        self.teleport_to_player(player, obstacles)

        target_pickup = self.find_pickup(pickups)

        if target_pickup:
            target_x = (
                target_pickup.rect.centerx
                - self.rect.width // 2
            )
        else:
            target_x = (
                player.rect.x
                - player.direction * (self.index + 1) * 48
            )

        dx = target_x - self.rect.x

        if abs(dx) > 8:
            self.direction = 1 if dx > 0 else -1
            self.moving = True
        else:
            dx = 0
            self.moving = False

        distance_from_player = abs(
            player.rect.centerx - self.rect.centerx
        )

        current_speed = (
            self.catchup_speed
            if distance_from_player > 250
            else self.speed
        )

        player_platform = self.get_player_platform(
            player,
            obstacles
        )

        if player_platform and self.on_ground:
            platform = player_platform.rect

            target_is_on_platform = (
                target_x + self.rect.width > platform.left
                and target_x < platform.right
            )

            close_to_platform = (
                self.rect.centerx >= platform.left - 140
                and self.rect.centerx <= platform.right + 140
            )

            if target_is_on_platform and close_to_platform:
                self.jump(now)

        if (
            self.on_ground
            and player.rect.bottom < self.rect.bottom - 35
            and abs(player.rect.centerx - self.rect.centerx) < 260
        ):
            self.jump(now)

        old_rect = self.rect.copy()

        if dx != 0:
            move_x = current_speed if dx > 0 else -current_speed

            next_rect = self.rect.copy()
            next_rect.x += move_x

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
            else:
                self.rect.x += move_x

        if self.on_ground:
            for obstacle in obstacles:
                if not obstacle.alive or not obstacle.is_hazard:
                    continue

                hazard_probe = self.rect.copy()
                hazard_probe.x += self.direction * 12
                hazard_probe.width = 18
                hazard_probe.y = self.rect.bottom - 28
                hazard_probe.height = 28

                if hazard_probe.colliderect(obstacle.rect):
                    self.jump(now)
                    break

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

        for obstacle in obstacles:
            if not obstacle.alive or not obstacle.is_hazard:
                continue

            if self.rect.colliderect(obstacle.rect):
                self.take_damage(1, now)

        self.rect.x = max(
            0,
            min(self.rect.x, WORLD_WIDTH - self.rect.width)
        )

        if self.animation:
            self.animation.update(self.moving)

    def update(self, player, enemies, now, obstacles=None, pickups=None):
        if obstacles is None:
            obstacles = []

        if pickups is None:
            pickups = []

        self.regenerate(now)

        self.update_movement(
            player,
            obstacles,
            now,
            pickups
        )

        for pickup in pickups:
            pickup.collect(self)

        alive_enemies = [
            enemy for enemy in enemies
            if enemy.alive
        ]

        if not alive_enemies:
            self.attack_target = None
            return

        target = min(
            alive_enemies,
            key=lambda enemy: abs(
                enemy.rect.centerx - self.rect.centerx
            )
        )

        distance = abs(
            target.rect.centerx - self.rect.centerx
        )

        if distance <= self.attack_range:
            if now - self.last_attack >= self.attack_cooldown:
                target.take_damage(1)

                self.last_attack = now
                self.attack_target = target.rect.center
                self.attack_effect_until = now + 140

    def draw_health(self, screen, x, y):
        width = 36
        height = 4

        bar_x = x - width // 2
        bar_y = y - 24

        pygame.draw.rect(
            screen,
            (30, 30, 30),
            (bar_x, bar_y, width, height)
        )

        pygame.draw.rect(
            screen,
            (65, 205, 90),
            (
                bar_x,
                bar_y,
                int(width * self.hp / self.max_hp),
                height
            )
        )

    def draw(self, screen, camera_x):
        x = self.rect.centerx - camera_x
        y = self.rect.y

        now = pygame.time.get_ticks()

        if self.attack_target and now < self.attack_effect_until:
            target_x = self.attack_target[0] - camera_x
            target_y = self.attack_target[1]

            beam_color = (
                (255, 120, 170)
                if self.index == 1
                else (100, 190, 255)
            )

            pygame.draw.line(
                screen,
                beam_color,
                (x, y + 30),
                (target_x, target_y),
                4
            )

            pygame.draw.circle(
                screen,
                (235, 245, 255),
                (target_x, target_y),
                6
            )

        if self.animation:
            image = self.animation.get_image(self.moving)

            if self.direction == -1:
                image = pygame.transform.flip(
                    image, True, False
                )

            screen.blit(
                image,
                (
                    x - image.get_width() // 2,
                    self.rect.bottom - image.get_height()
                )
            )

        else:
            pygame.draw.ellipse(
                screen,
                self.color,
                (x - 19, y + 23, 38, 38)
            )

            pygame.draw.circle(
                screen,
                (235, 195, 165),
                (x, y + 12),
                15
            )

            pygame.draw.rect(
                screen,
                self.color,
                (x - 15, y + 38, 30, 20)
            )

        self.draw_health(screen, x, y)
