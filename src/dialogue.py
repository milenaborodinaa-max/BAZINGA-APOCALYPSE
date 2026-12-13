
import pygame
from pathlib import Path

from .settings import *


class DialogueSystem:
    def __init__(self, screen):
        self.screen = screen

        self.active = False
        self.lines = []
        self.current_line = 0

        self.portrait_cache = {}

        self.font = self.load_font(10)
        self.name_font = self.load_font(9)
        self.hint_font = self.load_font(8)

        self.ui_image = None
        self.load_ui()

    def load_font(self, size):
        try:
            return pygame.font.Font(str(FONT_PATH), size)
        except (pygame.error, FileNotFoundError):
            return pygame.font.Font(None, size + 5)

    def load_ui(self):
        image_path = IMAGES_DIR / "dialogue_box.png"

        try:
            image = pygame.image.load(
                str(image_path)
            ).convert_alpha()

            bounds = image.get_bounding_rect(min_alpha=1)

            if bounds.width > 0 and bounds.height > 0:
                image = image.subsurface(bounds).copy()

            target_width = SCREEN_WIDTH - 30
            target_height = 150

            self.ui_image = pygame.transform.smoothscale(
                image,
                (target_width, target_height)
            )

        except (pygame.error, FileNotFoundError):
            self.ui_image = None
            print("Не удалось загрузить dialogue_box.png")

    def start(self, lines):
        self.lines = lines
        self.current_line = 0
        self.active = bool(self.lines)

    def advance(self):
        if not self.active:
            return True

        self.current_line += 1

        if self.current_line >= len(self.lines):
            self.active = False
            self.lines = []
            self.current_line = 0
            return True

        return False

    def get_portrait(self, portrait_path):
        if not portrait_path:
            return None

        path = str(portrait_path)

        if path in self.portrait_cache:
            return self.portrait_cache[path]

        image_path = Path(path)

        possible_paths = [
            image_path,
            IMAGES_DIR / image_path,
            BASE_DIR / image_path
        ]

        for possible_path in possible_paths:
            if possible_path.is_file():
                try:
                    portrait = pygame.image.load(
                        str(possible_path)
                    ).convert_alpha()

                    self.portrait_cache[path] = portrait
                    return portrait

                except pygame.error:
                    print(
                        f"Не удалось загрузить портрет: {possible_path}"
                    )
                    return None

        print(f"Портрет не найден: {path}")
        return None

    def wrap_text(self, text, max_width):
        words = str(text).split()
        result = []
        current_line = ""

        for word in words:
            test_line = (
                current_line + " " + word
                if current_line
                else word
            )

            if self.font.size(test_line)[0] <= max_width:
                current_line = test_line
            else:
                if current_line:
                    result.append(current_line)

                current_line = word

        if current_line:
            result.append(current_line)

        return result

    def draw_fallback(self):
        width = SCREEN_WIDTH - 30
        height = 150

        rect = pygame.Rect(
            15,
            SCREEN_HEIGHT - height - 10,
            width,
            height
        )

        pygame.draw.rect(
            self.screen,
            (5, 5, 12),
            rect
        )

        pygame.draw.rect(
            self.screen,
            (145, 65, 220),
            rect,
            4
        )

        return rect

    def draw(self):
        if not self.active or not self.lines:
            return

        current_dialogue = self.lines[self.current_line]

        speaker = current_dialogue[0]
        text = current_dialogue[1]

        portrait_path = (
            current_dialogue[2]
            if len(current_dialogue) > 2
            else None
        )

        # Рисуем диалоговое окно
        if self.ui_image is not None:
            image_rect = self.ui_image.get_rect(
                midbottom=(
                    SCREEN_WIDTH // 2,
                    SCREEN_HEIGHT - 10
                )
            )

            self.screen.blit(
                self.ui_image,
                image_rect
            )

        else:
            image_rect = self.draw_fallback()

        # Внутренняя область окна
        # Все элементы диалога располагаются внутри нее
        inner_area = pygame.Rect(
            image_rect.left + 35,
            image_rect.top + 30,
            image_rect.width - 70,
            image_rect.height - 55
        )

        # Портрет персонажа
        portrait = self.get_portrait(portrait_path)

        if portrait is not None:
            portrait_size = 55

            portrait = pygame.transform.smoothscale(
                portrait,
                (portrait_size, portrait_size)
            )

            portrait_rect = portrait.get_rect(
                topleft=(
                    inner_area.left,
                    inner_area.top + 5
                )
            )

            # Не позволяем портрету выходить за внутреннюю область
            old_clip = self.screen.get_clip()

            self.screen.set_clip(inner_area)

            self.screen.blit(
                portrait,
                portrait_rect
            )

            self.screen.set_clip(old_clip)

        # Имя персонажа
        name_x = inner_area.left + 75
        name_y = inner_area.top

        name_surface = self.name_font.render(
            str(speaker),
            True,
            (210, 140, 255)
        )

        old_clip = self.screen.get_clip()
        self.screen.set_clip(inner_area)

        self.screen.blit(
            name_surface,
            (name_x, name_y)
        )

        # Текст диалога
        text_x = name_x
        text_y = inner_area.top + 25

        max_width = inner_area.right - text_x

        wrapped_lines = self.wrap_text(
            text,
            max_width
        )

        line_height = self.font.get_linesize()

        max_lines = max(
            1,
            (inner_area.bottom - text_y) // line_height
        )

        for index, line in enumerate(wrapped_lines[:max_lines]):
            rendered_text = self.font.render(
                line,
                True,
                (255, 255, 255)
            )

            self.screen.blit(
                rendered_text,
                (
                    text_x,
                    text_y + index * line_height
                )
            )

        self.screen.set_clip(old_clip)
