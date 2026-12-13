import pygame
import json
import random
import math
from pathlib import Path

from .settings import *
from .player import Player
from .enemy import Enemy
from .companion import Companion
from .camera import Camera
from .weapon import Weapon
from .dialogue import DialogueSystem
from .obstacle import Obstacle
from .pickup import HealthPickup
from .fragment import PortalFragment
from .frazochki import Banter


class Game:
    def __init__(self, screen):
        self.screen = screen
        self.clock = pygame.time.Clock()

        self.sound_folder = (
            Path(__file__).resolve().parent.parent
            / "assets" / "sound"
        )

        self.current_music = None
        self.music_enabled = False
        self.sounds = {}

        self.menu_volume = MASTER_VOLUME
        self.game_volume = min(1.0, MASTER_VOLUME + 0.25)

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()

            self.music_enabled = True

        except pygame.error:
            self.music_enabled = False

        self.load_sounds()

        background_folder = IMAGES_DIR / "background"
        environment_folder = IMAGES_DIR / "environment"

        self.background_images = [
            pygame.image.load(
                str(background_folder / "bg1.png")
            ).convert(),
            pygame.image.load(
                str(background_folder / "bg2.png")
            ).convert()
        ]

        try:
            self.portal_image = pygame.image.load(
                str(environment_folder / "portal.png")
            ).convert_alpha()

            self.portal_image = pygame.transform.scale(
                self.portal_image, (150, 150)
            )

        except (pygame.error, FileNotFoundError):
            self.portal_image = None

        self.font = pygame.font.Font(str(FONT_PATH), 10)
        self.big_font = pygame.font.Font(str(MENU_FONT_PATH), 36)
        self.menu_font = pygame.font.Font(str(MENU_FONT_PATH), 20)
        self.menu_small_font = pygame.font.Font(str(MENU_FONT_PATH), 13)
        self.small_font = pygame.font.Font(str(FONT_PATH), 8)

        self.victory_font = pygame.font.Font(str(MENU_FONT_PATH), 40)
        self.victory_subtitle_font = pygame.font.Font(
            str(MENU_FONT_PATH), 24
        )
        self.victory_game_font = pygame.font.Font(
            str(MENU_FONT_PATH), 36
        )

        self.camera = Camera()
        self.weapon = Weapon()
        self.dialogue = DialogueSystem(screen)
        self.banter = Banter()

        self.low_hp_banter_played = False
        self.state = "splash"
        self.menu_index = 0
        self.pause_index = 0
        self.volume_index = 0

        self.menu_buttons = []
        self.settings_buttons = []
        self.pause_buttons = []

        self.has_saved_progress = False
        self.settings_return_state = "menu"

        self.portal_world_x = WORLD_WIDTH - 100

        self.portal_button_rect = pygame.Rect(
            SCREEN_WIDTH // 2 - 155,
            SCREEN_HEIGHT - 85,
            310, 48
        )

        self.zoom_start = 0
        self.zoom_duration = 1200
        self.zoom_image = None
        self.zoom_target = (0, 0)

        self.confetti = []
        self.victory_start = 0

        leonard = str(
            IMAGES_DIR / "leonard" / "lnerd.idle.png"
        )
        penny = str(
            IMAGES_DIR / "penny" / "penny.idle.png"
        )
        sheldon = str(
            IMAGES_DIR / "sheldon" / "sheldon.idle.png"
        )

        self.intro_lines = [
            ("Леонард", "летсго проходить, вы готовы?", leonard),
            ("Пенни", "oh god нам что придется убивать прищельцев?", penny),
            ("Шэлдон", "да верно пенни, изучив игру я понял что нам предстоит 'убивать' инопланетян", sheldon),
            ("Леонард", "нам нужно собрать 5 кристаллов чтобы починить портал", leonard),
            ("Пенни", "supar но че они так высоко?", penny),
            ("Шэлдон", "вероятно, разрабы решили проверить наши навыки паркура", sheldon),
            ("Леонард", "так собираем кристаллы и проходим игру!", leonard)
        ]

        self.fragment_dialogues = [
            [
                ("Леонард", "первый кристалл найден!", leonard),
                ("Пенни", "amazing но конечно ему надо быть так высоко", penny)
            ],
            [
                ("Леонард", "второй кристалл найден!", leonard),
                ("Шэлдон", "неплохо, надеюсь вы ничего не испортите", sheldon)
            ],
            [
                ("Леонард", "третий кристалл найден!", leonard),
                ("Пенни", "wow неужели полуечается ", penny)
            ],
            [
                ("Леонард", "четвёртый кристалл найден!", leonard),
                ("Шэлдон", "остался последний, надеюсь мы пройдем эту игру", sheldon)
            ],
            [
                ("Леонард", "пятый кристалл! остался последний", leonard),
                ("Пенни", "okay осталось добратся до портала", penny),
                ("Шэлдон", "портал находится в конце карты ребятки, предлагаю не терять время", sheldon)
            ]
        ]

        self.portal_repair_lines = [
            ("Леонард", "and here he is!мы наконец добрались до портала", leonard),
            ("Пенни", "стоп это что портал из РиМ?", penny),
            ("Шэлдон", "и вправду, инетресно сколько разраб заплатил за АП?", sheldon),
            ("Леонард", "хыаххах,ладно начнем, активирую портал", leonard),
            ("Пенни", "hooray у нас получилось", penny),
            ("Шэлдон", "леонард а не плохую игру ты посоветовал", sheldon)
        ]

        self.highscore = self.load_highscore()
        self.reset_game()
        self.apply_volume()
        self.update_music()

    def load_sounds(self):
        if not self.music_enabled:
            return

        sound_files = {
            "attack": "attack.wav",
            "jump": "jump.wav",
            "pickup": "pickup.wav",
            "defeat": "defeat.wav",
            "victory": "victory.mp3",
            "confetti": "hlopyshki.mp3"
        }

        for name, filename in sound_files.items():
            path = self.sound_folder / filename

            try:
                if path.is_file():
                    self.sounds[name] = pygame.mixer.Sound(
                        str(path)
                    )
                else:
                    print(f"звуковой файл не найден: {path}")

            except pygame.error as error:
                print(f"не удалось загрузить {filename}: {error}")

    def play_sound(self, name):
        if not self.music_enabled:
            return

        sound = self.sounds.get(name)

        if sound is None:
            return

        try:
            sound.set_volume(self.game_volume)
            sound.play()
        except pygame.error:
            pass

    def get_music_path(self, name):
        for extension in (".mp3", ".ogg", ".wav"):
            path = self.sound_folder / f"{name}{extension}"

            if path.is_file():
                return path

        return None

    def get_current_volume(self):
        if self.current_music == "menu_music":
            return self.menu_volume

        return self.game_volume

    def update_music(self):
        if not self.music_enabled:
            return

        if self.state in ("portal_zoom", "victory"):
            if self.current_music is not None:
                pygame.mixer.music.stop()
                self.current_music = None
            return

        if self.state in ("splash", "menu"):
            music_name = "menu_music"

        elif (
            self.state == "settings"
            and self.settings_return_state == "menu"
        ):
            music_name = "menu_music"

        else:
            music_name = "game_music"

        if self.current_music == music_name:
            self.apply_volume()
            return

        music_path = self.get_music_path(music_name)

        if music_path is None:
            pygame.mixer.music.stop()
            self.current_music = music_name
            return

        try:
            pygame.mixer.music.stop()
            pygame.mixer.music.load(str(music_path))
            self.current_music = music_name
            self.apply_volume()
            pygame.mixer.music.play(-1)

        except pygame.error:
            self.current_music = None

    def load_highscore(self):
        try:
            with open(
                HIGHSCORE_FILE, "r", encoding="utf-8"
            ) as file:
                return json.load(file).get("highscore", 0)

        except (FileNotFoundError, json.JSONDecodeError):
            return 0

    def save_highscore(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)

        with open(
            HIGHSCORE_FILE, "w", encoding="utf-8"
        ) as file:
            json.dump(
                {"highscore": self.highscore},
                file,
                ensure_ascii=False,
                indent=4
            )

    def apply_volume(self):
        try:
            pygame.mixer.music.set_volume(
                self.get_current_volume()
            )
        except pygame.error:
            pass

    def change_volume(self, music_type, amount):
        if music_type == "menu":
            self.menu_volume = max(
                0.0,
                min(1.0, round(self.menu_volume + amount, 2))
            )
        else:
            self.game_volume = max(
                0.0,
                min(1.0, round(self.game_volume + amount, 2))
            )

        self.apply_volume()

    def reset_game(self):
        self.player = Player(150, GROUND_Y - PLAYER_HEIGHT)
        self.weapon = Weapon()

        self.companions = [
            Companion(70, "Пенни", (210, 125, 155), 1),
            Companion(20, "Шэлдон", (90, 130, 190), 2)
        ]

        self.enemies = []
        self.pickups = []
        self.score = 0
        self.wave = 1
        self.max_waves = 3
        self.last_wave_time = pygame.time.get_ticks()

        self.banter = Banter()
        self.low_hp_banter_played = False

        self.fragment_count = 0
        self.portal_repaired = False
        self.portal_glow = 0

        self.zoom_image = None
        self.confetti = []

        self.obstacles = [
            Obstacle(470, GROUND_Y - 70, 70, 70, "crate", 3),
            Obstacle(1250, GROUND_Y - 70, 70, 70, "barrel", 3),
            Obstacle(1980, GROUND_Y - 70, 70, 70, "crate", 3),
            Obstacle(2800, GROUND_Y - 70, 140, 70, "barrier", 5),
            Obstacle(3600, GROUND_Y - 70, 70, 70, "barrel", 3),
            Obstacle(3850, GROUND_Y - 70, 70, 70, "crate", 3),

            Obstacle(650, 455, 125, 60, "platform"),
            Obstacle(825, 390, 75, 60, "platform"),
            Obstacle(970, 430, 145, 60, "platform"),

            Obstacle(1810, 455, 150, 60, "platform"),
            Obstacle(2020, 385, 85, 60, "platform"),
            Obstacle(2150, 440, 100, 60, "platform"),

            Obstacle(2650, 455, 140, 60, "platform"),
            Obstacle(2850, 390, 75, 60, "platform"),

            Obstacle(3100, 450, 100, 60, "platform"),
            Obstacle(3260, 370, 150, 60, "platform"),
            Obstacle(3470, 430, 100, 60, "platform"),

            Obstacle(1000, GROUND_Y - 70, 70, 70, "stone2"),
            Obstacle(2180, GROUND_Y - 70, 70, 70, "stone2"),
            Obstacle(2800, GROUND_Y - 70, 70, 70, "stone2"),
            Obstacle(3370, GROUND_Y - 70, 70, 70, "stone2"),

            Obstacle(570, GROUND_Y - 22, 70, 22, "spikes"),
            Obstacle(1150, GROUND_Y - 22, 84, 22, "spikes"),
            Obstacle(1450, GROUND_Y - 22, 70, 22, "spikes"),
            Obstacle(1730, GROUND_Y - 22, 84, 22, "spikes"),
            Obstacle(2300, GROUND_Y - 22, 70, 22, "spikes"),
            Obstacle(2550, GROUND_Y - 22, 84, 22, "spikes"),
            Obstacle(2920, GROUND_Y - 22, 70, 22, "spikes"),
            Obstacle(3550, GROUND_Y - 22, 84, 22, "spikes"),
            Obstacle(3900, GROUND_Y - 22, 70, 22, "spikes"),

            Obstacle(1120, GROUND_Y - 18, 55, 18, "electric"),
            Obstacle(1640, GROUND_Y - 18, 55, 18, "electric"),
            Obstacle(2440, GROUND_Y - 18, 55, 18, "electric"),
            Obstacle(3000, GROUND_Y - 18, 55, 18, "electric"),
            Obstacle(3750, GROUND_Y - 18, 55, 18, "electric")
        ]

        self.fragments = [
            PortalFragment(850, 390 - 120 - 32, 1),
            PortalFragment(2060, 385 - 120 - 32, 2),
            PortalFragment(2700, 455 - 120 - 32, 3),
            PortalFragment(3330, 370 - 120 - 32, 4),
            PortalFragment(3970, GROUND_Y - 135 - 32, 5)
        ]

        self.pickups = [
            HealthPickup(900, GROUND_Y - 70),
            HealthPickup(2300, GROUND_Y - 70),
            HealthPickup(3200, GROUND_Y - 70)
        ]

        self.spawn_wave()
        self.camera.update(self.player)

    def start_intro(self):
        self.has_saved_progress = False
        self.reset_game()
        self.story_start = pygame.time.get_ticks()
        self.state = "story"

    def spawn_wave(self):
        wave_enemies = {
            1: 8,
            2: 12,
            3: 25
        }

        amount = wave_enemies.get(self.wave, 0)

        if self.wave == 1:
            start_x = min(
                self.player.rect.x + 450,
                WORLD_WIDTH - ENEMY_WIDTH
            )
            end_x = WORLD_WIDTH - ENEMY_WIDTH

        else:
            start_x = max(200, self.player.rect.x - 900)
            end_x = min(
                WORLD_WIDTH - ENEMY_WIDTH,
                self.player.rect.x + 1300
            )

        available_positions = list(
            range(start_x, end_x + 1, 130)
        )

        random.shuffle(available_positions)

        platforms = [
            obstacle for obstacle in self.obstacles
            if obstacle.alive
            and obstacle.kind == "platform"
            and obstacle.rect.right >= start_x
            and obstacle.rect.left <= end_x
        ]

        for i in range(amount):
            if platforms and i % 4 == 1:
                platform = random.choice(platforms)

                x = random.randint(
                    platform.rect.left,
                    max(
                        platform.rect.left,
                        platform.rect.right - ENEMY_WIDTH
                    )
                )

                y = platform.rect.top - ENEMY_HEIGHT
                self.enemies.append(Enemy(x, y))

            elif available_positions:
                x = available_positions.pop()
                self.enemies.append(Enemy(x))

            else:
                x = random.randint(start_x, end_x)
                self.enemies.append(Enemy(x))

    def resolve_obstacle_collisions(self, old_rect):
        self.player.on_ground = False

        if self.player.rect.bottom >= GROUND_Y:
            self.player.rect.bottom = GROUND_Y
            self.player.velocity_y = 0
            self.player.on_ground = True

        for obstacle in self.obstacles:
            if not obstacle.alive:
                continue

            if obstacle.is_hazard or obstacle.kind == "platform":
                continue

            rect = obstacle.rect

            if not self.player.rect.colliderect(rect):
                continue

            if (
                self.player.velocity_y >= 0
                and old_rect.bottom <= rect.top
            ):
                self.player.rect.bottom = rect.top
                self.player.velocity_y = 0
                self.player.on_ground = True

            elif (
                self.player.velocity_y < 0
                and old_rect.top >= rect.bottom
            ):
                self.player.rect.top = rect.bottom
                self.player.velocity_y = 0

            elif old_rect.right <= rect.left:
                self.player.rect.right = rect.left

            elif old_rect.left >= rect.right:
                self.player.rect.left = rect.right

        if self.player.velocity_y < 0:
            return

        for obstacle in self.obstacles:
            if not obstacle.alive or obstacle.kind != "platform":
                continue

            platform = obstacle.rect

            horizontal_overlap = (
                self.player.rect.right > platform.left
                and self.player.rect.left < platform.right
            )

            crossed_platform = (
                old_rect.bottom <= platform.top
                and self.player.rect.bottom >= platform.top
            )

            if horizontal_overlap and crossed_platform:
                self.player.rect.bottom = platform.top
                self.player.velocity_y = 0
                self.player.on_ground = True
                break

    def check_hazards(self, now):
        for obstacle in self.obstacles:
            if not obstacle.alive or not obstacle.is_hazard:
                continue

            if self.player.rect.colliderect(obstacle.rect):
                self.player.take_damage(1, now)

    def handle_destroyed_objects(self):
        destroyed = [
            obstacle for obstacle in self.obstacles
            if not obstacle.alive and obstacle.destructible
        ]

        for obstacle in destroyed:
            if random.random() < 0.35:
                self.pickups.append(
                    HealthPickup(
                        obstacle.rect.centerx - 12,
                        obstacle.rect.y - 28
                    )
                )

        self.obstacles = [
            obstacle for obstacle in self.obstacles
            if obstacle.alive
        ]

    def handle_fragment_collection(self):
        for fragment in self.fragments:
            if fragment.collect(self.player):
                self.fragment_count += 1
                self.play_sound("pickup")

                self.dialogue.start(
                    self.fragment_dialogues[self.fragment_count - 1]
                )

                self.banter = Banter()
                self.state = "fragment_dialogue"
                return True

        return False

    def portal_is_near(self):
        return (
            self.fragment_count == 5
            and abs(
                self.player.rect.centerx - self.portal_world_x
            ) < 125
        )

    def repair_portal(self):
        if self.fragment_count != 5 or self.portal_repaired:
            return

        if not self.portal_is_near():
            return

        self.banter = Banter()
        self.dialogue.start(self.portal_repair_lines)
        self.state = "portal_dialogue"

    def start_portal_zoom(self):
        self.portal_repaired = True
        self.has_saved_progress = False

        self.draw_background()
        self.draw_characters()

        self.zoom_image = self.screen.copy()

        self.zoom_target = (
            self.portal_world_x - self.camera.offset,
            GROUND_Y - 75
        )

        self.zoom_start = pygame.time.get_ticks()
        self.state = "portal_zoom"

        if self.score > self.highscore:
            self.highscore = self.score
            self.save_highscore()

    def start_victory(self):
        self.state = "victory"
        self.victory_start = pygame.time.get_ticks()

        self.play_sound("victory")
        self.play_sound("confetti")

        colors = [
            (255, 70, 120),
            (255, 220, 70),
            (90, 220, 255),
            (160, 90, 255),
            (80, 240, 140),
            (255, 150, 60)
        ]

        self.confetti = []

        for i in range(180):
            side = random.choice((-1, 1))

            self.confetti.append({
                "x": 0.0 if side == 1 else float(SCREEN_WIDTH),
                "y": float(SCREEN_HEIGHT),
                "vx": random.uniform(100, 650) * side,
                "vy": random.uniform(-950, -450),
                "size": random.randint(5, 12),
                "color": random.choice(colors),
                "angle": random.uniform(0, 360),
                "rotation": random.uniform(-250, 250)
            })

    def update_confetti(self):
        dt = min(self.clock.get_time() / 1000, 0.05)

        for particle in self.confetti:
            particle["x"] += particle["vx"] * dt
            particle["y"] += particle["vy"] * dt
            particle["vy"] += 380 * dt
            particle["vx"] *= 0.985
            particle["angle"] += particle["rotation"] * dt

        self.confetti = [
            particle for particle in self.confetti
            if particle["y"] < SCREEN_HEIGHT + 30
        ]

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.state == "splash":
                    self.state = "menu"

                elif self.state == "menu":
                    for index, rect in enumerate(self.menu_buttons):
                        if rect.collidepoint(event.pos):
                            self.select_menu_item(index)
                            break

                elif self.state == "paused":
                    for index, rect in enumerate(self.pause_buttons):
                        if rect.collidepoint(event.pos):
                            self.select_pause_item(index)
                            break

                elif self.state == "settings":
                    for name, rect in self.settings_buttons:
                        if rect.collidepoint(event.pos):
                            if name == "menu_minus":
                                self.change_volume("menu", -VOLUME_STEP)
                            elif name == "menu_plus":
                                self.change_volume("menu", VOLUME_STEP)
                            elif name == "game_minus":
                                self.change_volume("game", -VOLUME_STEP)
                            elif name == "game_plus":
                                self.change_volume("game", VOLUME_STEP)
                            elif name == "back":
                                self.state = self.settings_return_state

                elif self.state == "playing":
                    if (
                        self.portal_is_near()
                        and self.portal_button_rect.collidepoint(event.pos)
                    ):
                        self.repair_portal()

                    else:
                        shot_fired = self.weapon.shoot(
                            self.player,
                            self.enemies,
                            pygame.time.get_ticks(),
                            self.obstacles
                        )

                        if shot_fired:
                            self.play_sound("attack")

            if event.type == pygame.KEYDOWN:
                if self.state == "splash":
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.state = "menu"

                elif self.state == "menu":
                    menu_count = 4 if self.has_saved_progress else 3

                    if event.key in (pygame.K_UP, pygame.K_w):
                        self.menu_index = (
                            self.menu_index - 1
                        ) % menu_count

                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.menu_index = (
                            self.menu_index + 1
                        ) % menu_count

                    elif event.key == pygame.K_RETURN:
                        self.select_menu_item(self.menu_index)

                elif self.state == "settings":
                    if event.key in (pygame.K_UP, pygame.K_w):
                        self.volume_index = (
                            self.volume_index - 1
                        ) % 2

                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.volume_index = (
                            self.volume_index + 1
                        ) % 2

                    elif event.key == pygame.K_LEFT:
                        music_type = (
                            "menu" if self.volume_index == 0
                            else "game"
                        )
                        self.change_volume(music_type, -VOLUME_STEP)

                    elif event.key == pygame.K_RIGHT:
                        music_type = (
                            "menu" if self.volume_index == 0
                            else "game"
                        )
                        self.change_volume(music_type, VOLUME_STEP)

                    elif event.key in (
                        pygame.K_ESCAPE, pygame.K_BACKSPACE
                    ):
                        self.state = self.settings_return_state

                elif self.state == "intro":
                    if event.key == pygame.K_RETURN:
                        if self.dialogue.advance():
                            self.state = "playing"

                elif self.state == "fragment_dialogue":
                    if event.key == pygame.K_RETURN:
                        if self.dialogue.advance():
                            self.state = "playing"

                elif self.state == "portal_dialogue":
                    if event.key == pygame.K_RETURN:
                        if self.dialogue.advance():
                            self.start_portal_zoom()

                elif self.state == "playing":
                    if event.key == pygame.K_ESCAPE:
                        self.state = "paused"
                        self.pause_index = 0

                    elif event.key == pygame.K_SPACE:
                        self.player.jump()

                    elif event.key == pygame.K_e:
                        self.repair_portal()

                elif self.state == "paused":
                    if event.key == pygame.K_ESCAPE:
                        self.state = "playing"

                    elif event.key == pygame.K_RETURN:
                        self.select_pause_item(self.pause_index)

                    elif event.key in (pygame.K_UP, pygame.K_w):
                        self.pause_index = (
                            self.pause_index - 1
                        ) % 3

                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.pause_index = (
                            self.pause_index + 1
                        ) % 3

                elif self.state == "game_over":
                    if event.key == pygame.K_RETURN:
                        self.reset_game()
                        self.state = "playing"

                    elif event.key == pygame.K_ESCAPE:
                        self.has_saved_progress = False
                        self.state = "menu"

                elif self.state == "victory":
                    if event.key in (
                        pygame.K_RETURN, pygame.K_ESCAPE
                    ):
                        elapsed = (
                            pygame.time.get_ticks()
                            - self.victory_start
                        )

                        if elapsed > 1000:
                            for name in ("victory", "confetti"):
                                sound = self.sounds.get(name)

                                if sound is not None:
                                    sound.stop()

                            self.has_saved_progress = False
                            self.menu_index = 0
                            self.state = "menu"

        return True

    def select_menu_item(self, index):
        if self.has_saved_progress:
            if index == 0:
                self.state = "playing"

            elif index == 1:
                self.start_intro()

            elif index == 2:
                self.settings_return_state = "menu"
                self.state = "settings"

            elif index == 3:
                pygame.event.post(
                    pygame.event.Event(pygame.QUIT)
                )

        else:
            if index == 0:
                self.start_intro()

            elif index == 1:
                self.settings_return_state = "menu"
                self.state = "settings"

            elif index == 2:
                pygame.event.post(
                    pygame.event.Event(pygame.QUIT)
                )

    def select_pause_item(self, index):
        if index == 0:
            self.state = "playing"

        elif index == 1:
            self.settings_return_state = "paused"
            self.state = "settings"

        elif index == 2:
            self.has_saved_progress = True
            self.menu_index = 0
            self.state = "menu"

    def update(self):
        if self.state == "story":
            elapsed = pygame.time.get_ticks() - self.story_start

            if elapsed >= 5000:
                self.dialogue.start(self.intro_lines)
                self.state = "intro"

            return

        if self.state == "portal_zoom":
            elapsed = pygame.time.get_ticks() - self.zoom_start

            if elapsed >= self.zoom_duration:
                self.start_victory()

            return

        if self.state == "victory":
            self.update_confetti()
            return

        if self.state != "playing":
            return

        now = pygame.time.get_ticks()
        keys = pygame.key.get_pressed()

        old_rect = self.player.rect.copy()
        self.player.update(keys)

        if self.player.jumped_this_frame:
            self.play_sound("jump")

        self.resolve_obstacle_collisions(old_rect)
        self.check_hazards(now)
        self.weapon.update(now)

        old_pickup_count = len(self.pickups)

        for pickup in self.pickups:
            pickup.update(self.player)

        for companion in self.companions:
            companion.update(
                self.player,
                self.enemies,
                now,
                self.obstacles,
                self.pickups
            )

        self.pickups = [
            pickup for pickup in self.pickups
            if pickup.alive
        ]

        if len(self.pickups) < old_pickup_count:
            self.play_sound("pickup")
            self.banter.trigger("pickup", now)

        for fragment in self.fragments:
            fragment.update()

        if self.handle_fragment_collection():
            self.camera.update(self.player)
            return

        for enemy in self.enemies:
            enemy.update(
                self.player,
                now,
                self.companions,
                self.obstacles
            )

        dead_enemies = [
            enemy for enemy in self.enemies
            if not enemy.alive
        ]

        if dead_enemies:
            self.banter.trigger("kill", now)

        for enemy in dead_enemies:
            self.score += SCORE_PER_ZOMBIE

            if random.random() < 0.20:
                self.pickups.append(
                    HealthPickup(
                        enemy.rect.centerx - 12,
                        enemy.rect.y
                    )
                )

        self.enemies = [
            enemy for enemy in self.enemies
            if enemy.alive
        ]

        self.handle_destroyed_objects()
        self.camera.update(self.player)

        self.portal_glow += 0.06

        if self.player.hp <= 0:
            self.state = "game_over"
            self.has_saved_progress = False
            self.play_sound("defeat")

            if self.score > self.highscore:
                self.highscore = self.score
                self.save_highscore()

            return

        if self.player.hp <= 2 and not self.low_hp_banter_played:
            self.banter.trigger("low_hp", now)
            self.low_hp_banter_played = True

        elif self.player.hp > 2:
            self.low_hp_banter_played = False

        self.banter.update(now, self.player)

        if (
            not self.enemies
            and self.fragment_count < 5
            and self.wave < self.max_waves
        ):
            if now - self.last_wave_time >= WAVE_DELAY * 3:
                self.wave += 1
                self.spawn_wave()
                self.last_wave_time = now
                self.banter.trigger("wave", now)

    def draw_background(self):
        start_segment = int(
            self.camera.offset // SCREEN_WIDTH
        )

        for segment_index in range(
            start_segment, start_segment + 3
        ):
            background = self.background_images[
                segment_index % len(self.background_images)
            ]

            world_x = segment_index * SCREEN_WIDTH
            screen_x = world_x - self.camera.offset

            self.screen.blit(background, (screen_x, 0))

        pygame.draw.rect(
            self.screen,
            (51, 42, 107),
            (
                0, GROUND_Y,
                SCREEN_WIDTH,
                SCREEN_HEIGHT - GROUND_Y
            )
        )

        pygame.draw.rect(
            self.screen,
            (51, 42, 107),
            (0, GROUND_Y, SCREEN_WIDTH, 12)
        )

    def draw_portal(self):
        x = self.portal_world_x - self.camera.offset
        y = GROUND_Y - 150

        pulse = (math.sin(self.portal_glow) + 1) / 2

        portal_rect = pygame.Rect(x - 75, y, 150, 150)

        if self.portal_image:
            self.screen.blit(self.portal_image, portal_rect)

        else:
            if self.fragment_count == 5:
                color = (
                    70 + int(pulse * 70),
                    150 + int(pulse * 70),
                    230
                )
            else:
                color = (65, 75, 105)

            pygame.draw.ellipse(
                self.screen,
                color,
                pygame.Rect(x - 34, y + 7, 68, 135),
                5
            )

            pygame.draw.ellipse(
                self.screen,
                (25, 35, 65),
                pygame.Rect(x - 25, y + 16, 50, 117)
            )

        if self.fragment_count == 5:
            for i in range(5):
                angle = self.portal_glow + i * 1.25

                px = x + int(math.cos(angle) * 45)
                py = y + 75 + int(math.sin(angle) * 55)

                pygame.draw.circle(
                    self.screen,
                    (160, 225, 255),
                    (px, py),
                    4
                )

        if not self.portal_repaired:
            label = self.small_font.render(
                "PORTAL", True, WHITE
            )

            self.screen.blit(
                label,
                label.get_rect(center=(x, y - 15))
            )

    def draw_hud(self):
        if self.fragment_count < 5:
            objective = (
                f"Фрагменты портала: {self.fragment_count}/5"
            )
        else:
            objective = "Цель: доберись до портала"

        texts = [
            f"HP: {max(0, self.player.hp)}",
            f"Очки: {self.score}",
            f"Волна: {self.wave}",
            objective,
            f"Рекорд: {self.highscore}"
        ]

        for index, text in enumerate(texts):
            font = self.small_font if index == 4 else self.font
            surface = font.render(text, True, WHITE)

            self.screen.blit(
                surface,
                (20, 15 + index * 25)
            )

    def draw_center_text(self, title, subtitle):
        title_surface = self.big_font.render(
            title, True, WHITE
        )

        subtitle_surface = self.menu_font.render(
            subtitle, True, WHITE
        )

        self.screen.blit(
            title_surface,
            title_surface.get_rect(
                center=(
                    SCREEN_WIDTH // 2,
                    SCREEN_HEIGHT // 2 - 35
                )
            )
        )

        self.screen.blit(
            subtitle_surface,
            subtitle_surface.get_rect(
                center=(
                    SCREEN_WIDTH // 2,
                    SCREEN_HEIGHT // 2 + 25
                )
            )
        )

    def draw_button(self, text, rect, selected=False):
        color = (
            (75, 105, 145) if selected
            else (40, 48, 65)
        )

        border = (0, 0, 0) if selected else (115, 135, 160)

        pygame.draw.rect(
            self.screen, color, rect, border_radius=5
        )

        pygame.draw.rect(
            self.screen, border, rect, 2, border_radius=5
        )

        label = self.menu_font.render(text, True, WHITE)

        self.screen.blit(
            label,
            label.get_rect(center=rect.center)
        )

    def draw_splash(self):
        self.draw_background()

        overlay = pygame.Surface(
            (SCREEN_WIDTH, SCREEN_HEIGHT),
            pygame.SRCALPHA
        )

        overlay.fill((10, 12, 22, 135))
        self.screen.blit(overlay, (0, 0))

        title = self.big_font.render(
            "BAZINGA APOCALYPSE",
            True,
            (100, 210, 255)
        )

        prompt = pygame.font.Font(str(MENU_FONT_PATH), 32).render(
            "PRESS ENTER",
            True,
            (0, 0, 0)
        )

        self.screen.blit(
            title,
            title.get_rect(center=(SCREEN_WIDTH // 2, 230))
        )

        self.screen.blit(
            prompt,
            prompt.get_rect(center=(SCREEN_WIDTH // 2, 330))
        )

    def draw_menu(self):
        self.draw_background()

        overlay = pygame.Surface(
            (SCREEN_WIDTH, SCREEN_HEIGHT),
            pygame.SRCALPHA
        )

        overlay.fill((10, 12, 22, 150))
        self.screen.blit(overlay, (0, 0))

        title = self.big_font.render(
            "BAZINGA APOCALYPSE",
            True,
            (100, 210, 255)
        )

        self.screen.blit(
            title,
            title.get_rect(center=(SCREEN_WIDTH // 2, 170))
        )

        self.menu_buttons = []

        if self.has_saved_progress:
            labels = [
                "CONTINUE GAME",
                "NEW GAME",
                "SETTINGS",
                "EXIT"
            ]
        else:
            labels = [
                "START GAME",
                "SETTINGS",
                "EXIT"
            ]

        for index, label in enumerate(labels):
            rect = pygame.Rect(
                SCREEN_WIDTH // 2 - 150,
                235 + index * 58,
                300, 45
            )

            self.menu_buttons.append(rect)

            self.draw_button(
                label, rect, index == self.menu_index
            )

    def draw_volume_row(
        self, label, value, y,
        minus_rect, plus_rect, selected
    ):
        label_surface = self.menu_font.render(
            label,
            True,
            YELLOW if selected else WHITE
        )

        self.screen.blit(
            label_surface,
            label_surface.get_rect(
                center=(SCREEN_WIDTH // 2, y - 35)
            )
        )

        self.draw_button("-", minus_rect, selected)
        self.draw_button("+", plus_rect, selected)

        volume_text = self.menu_font.render(
            f"{int(value * 100)}%",
            True,
            YELLOW
        )

        self.screen.blit(
            volume_text,
            volume_text.get_rect(
                center=(SCREEN_WIDTH // 2, y + 28)
            )
        )

        bar_rect = pygame.Rect(
            SCREEN_WIDTH // 2 - 85,
            y + 45,
            170, 15
        )

        pygame.draw.rect(
            self.screen, (55, 60, 75), bar_rect
        )

        fill_rect = pygame.Rect(
            bar_rect.x,
            bar_rect.y,
            int(bar_rect.width * value),
            bar_rect.height
        )

        pygame.draw.rect(
            self.screen, (75, 190, 130), fill_rect
        )

        pygame.draw.rect(
            self.screen, (115, 135, 160), bar_rect, 1
        )

    def draw_settings(self):
        self.draw_background()

        if self.settings_return_state == "paused":
            self.draw_characters()
            self.draw_hud()

        overlay = pygame.Surface(
            (SCREEN_WIDTH, SCREEN_HEIGHT),
            pygame.SRCALPHA
        )

        overlay.fill((10, 12, 22, 165))
        self.screen.blit(overlay, (0, 0))

        title = self.big_font.render(
            "SETTINGS", True, (100, 210, 255)
        )

        self.screen.blit(
            title,
            title.get_rect(center=(SCREEN_WIDTH // 2, 75))
        )

        menu_minus = pygame.Rect(290, 135, 55, 40)
        menu_plus = pygame.Rect(555, 135, 55, 40)

        game_minus = pygame.Rect(290, 275, 55, 40)
        game_plus = pygame.Rect(555, 275, 55, 40)

        back_rect = pygame.Rect(
            SCREEN_WIDTH // 2 - 150,
            465, 300, 45
        )

        self.settings_buttons = [
            ("menu_minus", menu_minus),
            ("menu_plus", menu_plus),
            ("game_minus", game_minus),
            ("game_plus", game_plus),
            ("back", back_rect)
        ]

        self.draw_volume_row(
            "MENU MUSIC",
            self.menu_volume,
            135,
            menu_minus,
            menu_plus,
            self.volume_index == 0
        )

        self.draw_volume_row(
            "GAME MUSIC",
            self.game_volume,
            275,
            game_minus,
            game_plus,
            self.volume_index == 1
        )

        self.draw_button("BACK", back_rect)

        controls = [
            
            "LEFT / RIGHT - CHANGE VOLUME",
            "A - MOVE LEFT",
            "D - MOVE RIGHT",
            "SPACE - JUMP",
            "LEFT MOUSE - PHYS GUN",
            "E - POCHINIT PORTAL",
            "ESC - BACK"
        ]

        for index, text in enumerate(controls):
            surface = self.menu_small_font.render(
                text, True, WHITE
            )

            self.screen.blit(
                surface,
                surface.get_rect(
                    center=(
                        SCREEN_WIDTH // 2,
                        330 + index * 16
                    )
                )
            )

    def draw_pause_menu(self):
        overlay = pygame.Surface(
            (SCREEN_WIDTH, SCREEN_HEIGHT),
            pygame.SRCALPHA
        )

        overlay.fill((5, 8, 20, 175))
        self.screen.blit(overlay, (0, 0))

        title = self.big_font.render(
            "PAUSE", True, (100, 210, 255)
        )

        self.screen.blit(
            title,
            title.get_rect(center=(SCREEN_WIDTH // 2, 175))
        )

        self.pause_buttons = []

        labels = [
            "CONTINUE",
            "SETTINGS",
            "MAIN MENU"
        ]

        for index, label in enumerate(labels):
            rect = pygame.Rect(
                SCREEN_WIDTH // 2 - 150,
                235 + index * 65,
                300, 48
            )

            self.pause_buttons.append(rect)

            self.draw_button(
                label, rect, index == self.pause_index
            )

    def draw_characters(self):
        for obstacle in self.obstacles:
            obstacle.draw(self.screen, self.camera.offset)

        self.draw_portal()

        for fragment in self.fragments:
            fragment.draw(self.screen, self.camera.offset)

        for pickup in self.pickups:
            pickup.draw(self.screen, self.camera.offset)

        for enemy in self.enemies:
            enemy.draw(self.screen, self.camera.offset)

        for companion in self.companions:
            companion.draw(self.screen, self.camera.offset)

        self.player.draw(
            self.screen, self.camera.offset
        )

        self.weapon.draw(
            self.screen,
            self.camera.offset,
            pygame.time.get_ticks()
        )

        self.weapon.draw_gun(
            self.screen,
            self.player,
            self.camera.offset
        )

    def draw_portal_button(self):
        if not self.portal_is_near():
            return

        if not hasattr(self, "portal_hint_image"):
            self.portal_hint_image = pygame.image.load(
                str(IMAGES_DIR / "dialogue_box.png")
            ).convert_alpha()

            self.portal_hint_image = pygame.transform.scale(
                self.portal_hint_image, (240, 80)
            )

        rect = self.portal_hint_image.get_rect(
            midtop=(SCREEN_WIDTH // 2, 20)
        )

        self.portal_button_rect = rect

        self.screen.blit(self.portal_hint_image, rect)

        label = self.font.render(
            "tap E", True, WHITE
        )

        self.screen.blit(
            label,
            label.get_rect(center=rect.center)
        )

    def draw_portal_zoom(self):
        if self.zoom_image is None:
            self.screen.fill((0, 0, 0))
            return

        elapsed = pygame.time.get_ticks() - self.zoom_start

        progress = min(
            1.0, elapsed / self.zoom_duration
        )

        smooth = progress * progress * (3 - 2 * progress)

        zoom = 1 + 11 * smooth

        crop_width = max(1, int(SCREEN_WIDTH / zoom))
        crop_height = max(1, int(SCREEN_HEIGHT / zoom))

        target_x, target_y = self.zoom_target

        center_x = (
            SCREEN_WIDTH / 2
            + (target_x - SCREEN_WIDTH / 2) * smooth
        )

        center_y = (
            SCREEN_HEIGHT / 2
            + (target_y - SCREEN_HEIGHT / 2) * smooth
        )

        crop_x = int(center_x - crop_width / 2)
        crop_y = int(center_y - crop_height / 2)

        crop_x = max(
            0, min(SCREEN_WIDTH - crop_width, crop_x)
        )

        crop_y = max(
            0, min(SCREEN_HEIGHT - crop_height, crop_y)
        )

        crop_rect = pygame.Rect(
            crop_x,
            crop_y,
            crop_width,
            crop_height
        )

        cropped = self.zoom_image.subsurface(crop_rect)

        zoomed = pygame.transform.scale(
            cropped,
            (SCREEN_WIDTH, SCREEN_HEIGHT)
        )

        self.screen.blit(zoomed, (0, 0))

        if progress > 0.85:
            fade_progress = (progress - 0.85) / 0.15

            alpha = min(
                255, int(fade_progress * 255)
            )

            overlay = pygame.Surface(
                (SCREEN_WIDTH, SCREEN_HEIGHT),
                pygame.SRCALPHA
            )

            overlay.fill((0, 0, 0, alpha))
            self.screen.blit(overlay, (0, 0))

    def draw_confetti(self):
        for particle in self.confetti:
            size = particle["size"]

            piece = pygame.Surface(
                (size, size * 2),
                pygame.SRCALPHA
            )

            piece.fill(particle["color"])

            rotated = pygame.transform.rotate(
                piece,
                particle["angle"]
            )

            rect = rotated.get_rect(
                center=(
                    int(particle["x"]),
                    int(particle["y"])
                )
            )

            self.screen.blit(rotated, rect)

    def draw_victory(self):
        self.screen.fill((0, 0, 0))
        self.draw_confetti()

        title = self.victory_font.render(
            "congrats", True, (255, 255, 255)
        )

        subtitle = self.victory_subtitle_font.render(
            "vy proshli", True, (255, 255, 255)
        )

        game_title = self.victory_game_font.render(
            "BAZINGA APOCALYPSE", True, (190, 140, 255)
        )

        self.screen.blit(
            title,
            title.get_rect(center=(SCREEN_WIDTH // 2, 210))
        )

        self.screen.blit(
            subtitle,
            subtitle.get_rect(center=(SCREEN_WIDTH // 2, 275))
        )

        self.screen.blit(
            game_title,
            game_title.get_rect(center=(SCREEN_WIDTH // 2, 330))
        )

    def draw_story(self):
        self.screen.fill((0, 0, 0))

        elapsed = pygame.time.get_ticks() - self.story_start

        alpha = min(
            255,
            max(0, int(elapsed / 900 * 255)),
            max(0, int((5000 - elapsed) / 900 * 255))
        )

        story_font = pygame.font.Font(str(FONT_PATH), 16)
        title_font = pygame.font.Font(str(FONT_PATH), 22)

        lines = [
            ("леонард, пенни и шэлдон",
             story_font, WHITE, 235),
            ("решили поиграть в",
             story_font, WHITE, 280),
            ("BAZINGA APOCALYPSE",
             title_font, (190, 140, 255), 340)
        ]
        

        for text, font, color, y in lines:
            surface = font.render(text, True, color)
            surface.set_alpha(alpha)

            self.screen.blit(
                surface,
                surface.get_rect(
                    center=(SCREEN_WIDTH // 2, y)
                )
            )

    def draw(self):
        if self.state == "story":
            self.draw_story()

        elif self.state == "splash":
            self.draw_splash()

        elif self.state == "menu":
            self.draw_menu()

        elif self.state == "settings":
            self.draw_settings()

        elif self.state == "portal_zoom":
            self.draw_portal_zoom()

        elif self.state == "victory":
            self.draw_victory()

        else:
            self.draw_background()

            if self.state in (
                "playing",
                "paused",
                "game_over",
                "intro",
                "fragment_dialogue",
                "portal_dialogue"
            ):
                self.draw_characters()

            if self.state == "playing":
                self.draw_hud()
                self.banter.draw(self.screen)
                self.draw_portal_button()

            elif self.state in (
                "intro",
                "fragment_dialogue",
                "portal_dialogue"
            ):
                self.dialogue.draw()

            elif self.state == "paused":
                self.draw_hud()
                self.draw_pause_menu()

            elif self.state == "game_over":
                self.draw_center_text(
                    "GAME OVER",
                    f"SCORE: {self.score}"
                )

        pygame.display.flip()

    def run(self):
        running = True

        while running:
            self.clock.tick(FPS)

            running = self.handle_events()

            if not running:
                break

            self.update_music()
            self.update()
            self.draw()