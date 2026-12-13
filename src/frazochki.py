
import pygame
import random
from pathlib import Path

from .settings import (
    FONT_PATH,
    IMAGES_DIR,
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    BASE_DIR
)


class Banter:
    def __init__(self):
        try:
            self.font = pygame.font.Font(str(FONT_PATH), 9)
            self.name_font = pygame.font.Font(str(FONT_PATH), 9)
        except (FileNotFoundError, pygame.error):
            self.font = pygame.font.Font(None, 18)
            self.name_font = pygame.font.Font(None, 18)

        self.current_character = ""
        self.current_text = ""
        self.display_until = 0

        self.last_banter = 0
        self.cooldown = 7000
        self.duration = 3500

        self.last_idle_time = 0
        self.last_idle_banter = 0

        self.recent_lines = []

        self.ui_image = None
        self.portrait_cache = {}

        self.portraits = {
            "Леонард": "leonard/lnerd.idle.png",
            "Пенни": "penny/penny.idle.png",
            "Шэлдон": "sheldon/sheldon.idle.png"
        }

        self.load_ui()

        self.dialogues = {
            "idle": [
                ("Пенни", "леонард, why ты такой МЕДЛЕННЫЙ?"),
                ("Шэлдон", "очень надеюсь что не проведу здесь остаток вечности изза тебя,леонард"),
                ("Леонард", "ну я же просто изучаю карту"),
                ("Пенни", "YEP очень продуктивнр"),
                ("Шэлдон", "научись уже играть леонард")
            ],

            "enemy": [
                ("Пенни", "обож леонард сзади"),
                ("Шэлдон", "кажись у нас проблемы"),
                ("Леонард", "да ты чтооо"),
                ("Пенни", "может тебе стоит посмотреть гайд по этой игре?"),
                ("Шэлдон", "тактика Леонарда снова безупречна(сарказм)")
            ],

            "low_hp": [
                ("Пенни", "oh no леонард ты щас проиграешь"),
                ("Шэлдон", "леонард надень уже очки наконец, иначе почему ты промахиваешься"),
                ("Леонард", "спасибо за невероятно полезный совет,шелдон(сарказм)"),
                ("Пенни", "whereis аптечки?")
            ],

            "pickup": [
                ("Леонард", "finally аптечка"),
                ("Пенни", "ну хоть чето полезное"),
                ("Шэлдон", "очень надеюсь что ты понимаешь как работает медицина ,хотя кого я обманываю")
            ],

            "kill": [
                ("Пенни", "ууу леонард ты что научился играть?"),
                ("Шэлдон", "совпадение,небольше"),
                ("Леонард", "хаха шэлдон только не завидуй"),
                ("Пенни", "шэлдон раз такой умный научился бы играть")
            ],

            "argument": [
                ("Пенни", "шэлдон, ты можешь хотябы РАЗ не командовать?"),
                ("Шэлдон", "я не командую, а всеголишь говорю правду"),
                ("Леонард", "maybe вы оба уже заткнетесь наконец?"),
                ("Пенни", "а ты вообще не влезай леонард следи за своей игрой"),
                ("Шэлдон", "я бы уже давно прошел если бы играл один"),
                ("Пенни", "тогда почему такое ощущение что за тебя играет 5летний ребенок?")
            ],

            "wave": [
                ("Леонард", "блен, кажется, новая волна"),
                ("Пенни", "yep кажись передышки нам не видать"),
                ("Шэлдон", "я готов в отличие от 'некоторых'")
            ]
        }

    def load_ui(self):
        image_path = IMAGES_DIR / "dialogue_box.png"

        try:
            image = pygame.image.load(
                str(image_path)
            ).convert_alpha()

            bounds = image.get_bounding_rect(min_alpha=1)

            if bounds.width > 0 and bounds.height > 0:
                image = image.subsurface(bounds).copy()

            self.ui_image = image

        except (pygame.error, FileNotFoundError):
            self.ui_image = None
            print("не удалось загрузить dialogue_box.png для фразочек")

    def get_portrait(self, character):
        portrait_path = self.portraits.get(character)

        if not portrait_path:
            return None

        if portrait_path in self.portrait_cache:
            return self.portrait_cache[portrait_path]

        image_path = Path(portrait_path)

        possible_paths = [
            IMAGES_DIR / image_path,
            BASE_DIR / "assets" / "images" / image_path
        ]

        for possible_path in possible_paths:
            if possible_path.is_file():
                try:
                    portrait = pygame.image.load(
                        str(possible_path)
                    ).convert_alpha()

                    self.portrait_cache[portrait_path] = portrait
                    return portrait

                except pygame.error:
                    print(
                        f"не удалось загрузить портрет: {possible_path}"
                    )
                    return None

        print(f"портрет не найден: {portrait_path}")
        return None

    def show(self, character, text, now):
        self.current_character = character
        self.current_text = text
        self.display_until = now + self.duration
        self.last_banter = now

    def trigger(self, event, now=None):
        if now is None:
            now = pygame.time.get_ticks()

        if now - self.last_banter < self.cooldown:
            return

        lines = self.dialogues.get(event, [])

        if not lines:
            return

        available = [
            line for line in lines
            if line not in self.recent_lines
        ]

        if not available:
            self.recent_lines.clear()
            available = lines

        character, text = random.choice(available)

        self.recent_lines.append((character, text))

        if len(self.recent_lines) > 5:
            self.recent_lines.pop(0)

        self.show(character, text, now)

    def update(self, now, player=None):
        if now < self.display_until:
            return

        if player is None:
            return

        if abs(player.rect.x - self.last_idle_time) < 2:
            if (
                now - self.last_idle_banter > 15000
                and now - self.last_banter > self.cooldown
            ):
                self.trigger("idle", now)
                self.last_idle_banter = now
        else:
            self.last_idle_time = player.rect.x

        if random.randint(1, 1000) == 1:
            self.trigger("argument", now)

    def wrap_text(self, text, max_width):
        words = str(text).split()
        lines = []
        current_line = ""

        for word in words:
            test_line = (
                word
                if not current_line
                else current_line + " " + word
            )

            if self.font.size(test_line)[0] <= max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)

                current_line = word

        if current_line:
            lines.append(current_line)

        return lines

    def draw_fallback(self, screen, rect):
        pygame.draw.rect(
            screen,
            (5, 5, 12),
            rect
        )

        pygame.draw.rect(
            screen,
            (145, 65, 220),
            rect,
            3
        )

    def draw(self, screen):
        now = pygame.time.get_ticks()

        if now >= self.display_until or not self.current_text:
            return

        screen_width = screen.get_width()
        screen_height = screen.get_height()

        box_width = min(650, screen_width - 40)
        box_height = 105

        box_x = (screen_width - box_width) // 2
        box_y = screen_height - box_height - 15

        if self.ui_image is not None:
            box_image = pygame.transform.smoothscale(
                self.ui_image,
                (box_width, box_height)
            )

            box_rect = box_image.get_rect(
                topleft=(box_x, box_y)
            )

            screen.blit(box_image, box_rect)

        else:
            box_rect = pygame.Rect(
                box_x,
                box_y,
                box_width,
                box_height
            )

            self.draw_fallback(screen, box_rect)

        inner_area = pygame.Rect(
            box_x + 25,
            box_y + 18,
            box_width - 50,
            box_height - 30
        )

        portrait = self.get_portrait(
            self.current_character
        )

        if portrait is not None:
            portrait_size = 58

            portrait = pygame.transform.smoothscale(
                portrait,
                (portrait_size, portrait_size)
            )

            portrait_rect = portrait.get_rect(
                topleft=(
                    inner_area.left,
                    inner_area.top + 4
                )
            )

            old_clip = screen.get_clip()
            screen.set_clip(inner_area)

            screen.blit(
                portrait,
                portrait_rect
            )

            screen.set_clip(old_clip)

        text_x = inner_area.left + 75
        name_y = inner_area.top + 2

        name_surface = self.name_font.render(
            str(self.current_character),
            True,
            (210, 140, 255)
        )

        old_clip = screen.get_clip()
        screen.set_clip(inner_area)

        screen.blit(
            name_surface,
            (text_x, name_y)
        )

        text_y = name_y + 25
        max_width = inner_area.right - text_x

        text_lines = self.wrap_text(
            self.current_text,
            max_width
        )

        line_height = self.font.get_linesize()

        max_lines = max(
            1,
            (inner_area.bottom - text_y) // line_height
        )

        for index, line in enumerate(text_lines[:max_lines]):
            text_surface = self.font.render(
                line,
                True,
                (255, 255, 255)
            )

            screen.blit(
                text_surface,
                (
                    text_x,
                    text_y + index * line_height
                )
            )

        screen.set_clip(old_clip)
