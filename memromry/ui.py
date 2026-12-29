# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""Drawing primitives and the visual language. Knows nothing about storage."""

from __future__ import annotations

import os
import random
from collections import OrderedDict

import pygame

from .platforms import ART, BIOS, GAMES, OTHER, SAVES, THEMES
from .sprites import Art, ready

WIDTH, HEIGHT = 640, 480
MARGIN = 20
HEADER, FOOTER = 70, 40

NIGHT, DUSK = (17, 11, 36), (30, 20, 58)    # the backdrop, top to bottom
PANEL, PANEL_LIT = (34, 24, 64), (46, 33, 84)
CHOSEN, CHOSEN_LIT = (54, 36, 96), (62, 42, 108)
LINE = (88, 70, 142)
TEXT = (248, 243, 255)
DIM = (212, 201, 238)
PINK = (255, 160, 202)
LAVENDER = (201, 180, 255)
MINT = (156, 238, 208)
WARN = (255, 208, 128)
INK = (28, 16, 50)                          # text on a pale fill

# Checked for colour-vision separation in this order; see docs/DESIGN.md.
# Each also has its own texture, so colour is never the only cue.
SERIES = {
    GAMES: ((125, 220, 180), "solid"),
    ART: ((255, 178, 122), "slash"),
    BIOS: ((124, 188, 255), "dots"),
    SAVES: ((255, 143, 190), "rows"),
    THEMES: ((234, 210, 108), "columns"),
    OTHER: ((169, 143, 255), "grid"),
    "unread": ((140, 126, 176), "sparse"),
}

SMALL, BODY = 16, 18
FONTS = os.path.join(os.path.dirname(__file__), "fonts")
BUBBLE_TEXT = 492                           # room for one line in the bubble above a list
SEAT = 29                                   # the row of ROM's picture that rests on a ledge


def size_text(count: int) -> str:
    """Decimal units, so the numbers match the label on the card."""
    value = float(count)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 999.5:
            break
        value /= 1000
    else:
        unit = "TB"
    if unit == "B":
        return f"{count} B"
    return f"{value:.1f} {unit}" if value < 99.95 else f"{value:.0f} {unit}"


def count_text(count: int, noun: str) -> str:
    return f"{count:,} {noun}{'' if count == 1 else 's'}"


def printable(text: str) -> str:
    """File names can hold anything, including bytes that are not valid text."""
    text = text.encode("utf-8", "replace").decode("utf-8")
    return "".join(c if c.isprintable() else "?" for c in text)


def blend(a: tuple, b: tuple, share: float) -> tuple:
    return tuple(round(x + (y - x) * share) for x, y in zip(a, b))


class Canvas:
    def __init__(self, fallback_fonts: tuple[str, ...] = ()):
        self.surface = pygame.Surface((WIDTH, HEIGHT))
        self.art = Art()
        self.cast: tuple[str, int, int, int] | None = None      # ROM: move, left, top, scale
        self._fallback = next((p for p in fallback_fonts if os.path.exists(p)), None)
        self._fonts: dict[tuple, pygame.font.Font] = {}
        self._texts: OrderedDict[tuple, pygame.Surface] = OrderedDict()
        self._shapes: OrderedDict[tuple, pygame.Surface] = OrderedDict()

    # Text ---------------------------------------------------------------------------

    def _font(self, size: int, bold: bool, text: str) -> pygame.font.Font:
        path = os.path.join(FONTS, f"DejaVuSans{'-Bold' if bold else ''}.ttf")
        font = self._fonts.get((path, size))
        if font is None:
            font = self._fonts[path, size] = pygame.font.Font(path, size)
        if self._fallback and not text.isascii() and None in font.metrics(text):
            key = (self._fallback, size)
            if key not in self._fonts:
                self._fonts[key] = pygame.font.Font(self._fallback, size)
            return self._fonts[key]
        return font

    def width(self, text: str, size: int = BODY, bold: bool = False) -> int:
        text = printable(text)
        return self._font(size, bold, text).size(text)[0]

    def text(self, text: str, x: int, y: int, size: int = BODY, colour=TEXT,
             bold: bool = False, right: bool = False, centre: bool = False) -> int:
        """Draw one line and return its width. y is the vertical middle of the line."""
        text = printable(text)
        key = (text, size, colour, bold)
        image = self._texts.get(key)
        if image is None:
            image = self._font(size, bold, text).render(text, True, colour)
            self._texts[key] = image
            if len(self._texts) > 240:
                self._texts.popitem(last=False)
        else:
            self._texts.move_to_end(key)
        left = x - image.get_width() if right else x - image.get_width() // 2 if centre else x
        self.surface.blit(image, (left, y - image.get_height() // 2))
        return image.get_width()

    def pixels(self, text: str, x: int, y: int, scale: int = 2, colour=TEXT,
               right: bool = False, centre: bool = False) -> int:
        """The pixel lettering, for names and headings. y is the middle of a capital letter."""
        image = self.art.word(text, scale, colour)
        left = x - image.get_width() if right else x - image.get_width() // 2 if centre else x
        self.surface.blit(image, (left, y - 7 * scale // 2))
        return image.get_width()

    def heading(self, text: str, x: int, y: int, width: int, colour=TEXT) -> None:
        """Pixel lettering where it can spell the title and fits; the reading font otherwise."""
        if self.art.can_write(text) and self.art.word(text, 2, colour).get_width() <= width:
            self.pixels(text, x, y, 2, colour)
        else:
            self.text(self.fit(text, width, BODY, True), x, y, BODY, colour, True)

    def fit(self, text: str, width: int, size: int = BODY, bold: bool = False) -> str:
        """Shorten in the middle: the end of a file name (region, disc, type) matters."""
        if self.width(text, size, bold) <= width:
            return text
        low, high = 0, len(text)
        while low < high:
            keep = (low + high + 1) // 2
            if self.width(_squeeze(text, keep), size, bold) <= width:
                low = keep
            else:
                high = keep - 1
        return _squeeze(text, low)

    def wrap(self, text: str, width: int, size: int = BODY, bold: bool = False) -> list[str]:
        lines, line = [], ""
        for word in text.split(" "):
            trial = f"{line} {word}" if line else word
            if self.width(trial, size, bold) <= width:
                line = trial
                continue
            if line:
                lines.append(line)
            while self.width(word, size, bold) > width:       # one very long word
                cut = next(n for n in range(len(word), 0, -1)
                           if n == 1 or self.width(word[:n], size, bold) <= width)
                lines.append(word[:cut])
                word = word[cut:]
            line = word
        return lines + [line]

    # Shapes -------------------------------------------------------------------------

    def box(self, rect, colour, outline: int = 0) -> None:
        pygame.draw.rect(self.surface, colour, rect, outline)

    def _shape(self, key: tuple, draw) -> pygame.Surface:
        """Anything with a gradient or a glow is drawn once and kept."""
        image = self._shapes.get(key)
        if image is None:
            image = self._shapes[key] = ready(draw(*key[1:]))
            if len(self._shapes) > 60:
                self._shapes.popitem(last=False)
        else:
            self._shapes.move_to_end(key)
        return image

    def panel(self, rect, top=PANEL_LIT, bottom=PANEL, edge=LINE) -> None:
        """A softly lit panel with stepped pixel corners."""
        x, y, wide, tall = rect
        self.surface.blit(self._shape(("panel", wide, tall, top, bottom, edge), _panel), (x, y))

    def glow(self, rect, colour=PINK, strength: int = 90) -> None:
        x, y, wide, tall = rect
        self.surface.blit(self._shape(("glow", wide, tall, colour, strength), _glow), (x - 16, y - 16))

    def halo(self, x: int, y: int, wide: int, tall: int, colour=PINK, strength: int = 70) -> None:
        """A round pool of light, centred on a point."""
        image = self._shape(("halo", wide, tall, colour, strength), _halo)
        self.surface.blit(image, (x - wide // 2, y - tall // 2))

    def icon(self, name: str, x: int, y: int, scale: int = 2) -> None:
        self.surface.blit(self.art.icon(name, scale), (x, y))

    def fill(self, rect, series: str) -> None:
        """An area in a category's colour and texture."""
        area = pygame.Rect(rect)
        tile = self._shape(("tile", series), _tile)
        self.surface.set_clip(area.clip(self.surface.get_rect()))
        for x in range(area.left, area.right, tile.get_width()):
            for y in range(area.top, area.bottom, tile.get_height()):
                self.surface.blit(tile, (x, y))
        self.surface.set_clip(None)

    def meter(self, x: int, y: int, width: int, height: int, share: float, chosen: bool) -> None:
        colour = PINK if chosen else MINT
        self.box((x, y, width, height), INK if chosen else PANEL_LIT)
        if share > 0:
            wide = max(2, round(width * min(1.0, share)))
            self.box((x, y, wide, height), colour)
            self.box((x, y, wide, 2), blend(colour, (255, 255, 255), 0.5))

    # Furniture ----------------------------------------------------------------------

    def backdrop(self) -> None:
        """Every screen starts here."""
        self.cast = None
        self.surface.blit(self._shape(("backdrop",), _backdrop), (0, 0))

    def rom(self, move: str, x: int, y: int, scale: int) -> None:
        """Put ROM on this screen, with x his centre line and y the ground under his boots."""
        self.cast = (move, x - 22 * scale, y - 38 * scale, scale)

    def bubble(self, text: str, rect, tail: str, size: int = SMALL) -> None:
        """A speech bubble. tail is the side ROM is on."""
        x, y, wide, tall = rect
        self.panel(rect, (62, 45, 108), (54, 38, 96), LAVENDER)
        middle = y + tall // 2
        for step in range(5):                   # a stepped tail, two pixels at a time
            half = max(0, 8 - step * 2)
            if tail == "down":
                left, down = x + wide // 2, y + tall - 2 + step * 2
                self.box((left - half - 2, down, half * 2 + 4, 2), LAVENDER)
                self.box((left - half, down, half * 2, 2), (54, 38, 96))
            else:
                left = x + wide - 2 + step * 2 if tail == "right" else x - step * 2
                self.box((left, middle - half - 2, 2, half * 2 + 4), LAVENDER)
                self.box((left, middle - half, 2, half * 2), (58, 41, 102))
        lines = self.wrap(text, wide - 24, size)
        top = middle - (len(lines) - 1) * (size + 4) // 2
        for number, line in enumerate(lines):
            self.text(line, x + 12, top + number * (size + 4), size, TEXT)

    def header(self, title: str, note: str, line: str, move: str) -> None:
        """The top of every list: a title, and ROM sitting on a shelf saying something."""
        self.backdrop()
        self.box((0, HEADER - 2, WIDTH, 2), LINE)
        self.box((0, HEADER, WIDTH, 2), INK)
        self.halo(586, 30, 150, 96)
        for x, y, wide, tall, colour in ((542, 52, 88, 2, LAVENDER), (542, 54, 88, 4, LINE),
                                         (550, 58, 6, 4, LINE), (616, 58, 6, 4, LINE)):
            self.box((x, y, wide, tall), colour)
        self.cast = (move, 586 - 44, 53 - SEAT * 2, 2)
        height = 18 if line else 34
        taken = self.text(note, 526, height, SMALL, DIM, right=True) + 16 if note else 0
        self.heading(title, MARGIN, height, 506 - taken)
        if line:
            self.bubble(line, (12, 34, BUBBLE_TEXT + 24, 28), "right")

    def footer(self, hints: list[tuple[str, str]], place: str = "") -> None:
        top = HEIGHT - FOOTER
        self.box((0, top, WIDTH, FOOTER), INK)
        self.box((0, top, WIDTH, 2), LINE)
        x, middle = 14, top + FOOTER // 2 + 1
        for button, label in hints:
            wide = max(26, self.art.word(button, 2, INK).get_width() + 14)
            self.panel((x, middle - 13, wide, 26), blend(LAVENDER, (255, 255, 255), 0.25), LAVENDER,
                       (128, 106, 190))
            self.pixels(button, x + wide // 2, middle, 2, INK, centre=True)
            x += wide + 7
            x += self.text(label, x, middle, SMALL, TEXT) + 15
        if place:
            self.text(place, WIDTH - 14, middle, SMALL, DIM, right=True)

    def message(self, title: str, body: str, top: int = 150) -> None:
        self.heading(title, (WIDTH - self.art.word(title, 2, TEXT).get_width()) // 2, top, WIDTH)
        for line in self.wrap(body, WIDTH - 140):
            top += 26
            self.text(line, WIDTH // 2, top + 12, BODY, DIM, centre=True)


def _squeeze(text: str, keep: int) -> str:
    tail = keep // 2
    return text[:keep - tail] + "\u2026" + (text[-tail:] if tail else "")


# Pictures drawn once -----------------------------------------------------------------------------

def _backdrop() -> pygame.Surface:
    """Midnight, with a few pixel stars."""
    image = pygame.Surface((WIDTH, HEIGHT))
    for y in range(0, HEIGHT, 4):               # bands, so the gradient looks drawn rather than smooth
        image.fill(blend(NIGHT, DUSK, y / HEIGHT), (0, y, WIDTH, 4))
    stars = random.Random(35)
    for _ in range(46):
        x, y = stars.randrange(0, WIDTH, 2), stars.randrange(0, HEIGHT - FOOTER, 2)
        image.fill(stars.choice(((54, 40, 96), (66, 48, 112), (84, 58, 124))), (x, y, 2, 2))
    return image


def _panel(wide: int, tall: int, top: tuple, bottom: tuple, edge: tuple) -> pygame.Surface:
    image = pygame.Surface((wide, tall), pygame.SRCALPHA)

    def row(y: int, height: int) -> int:        # how far the corner steps in on this row
        near = min(y, height - 1 - y)
        return 4 if near < 2 else 2 if near < 4 else 0
    for y in range(tall):
        inset = row(y, tall)
        image.fill(edge, (inset, y, wide - 2 * inset, 1))
    for y in range(tall - 4):
        inset = row(y, tall - 4)
        colour = blend(top, bottom, y / max(1, tall - 5))
        if y < 2:
            colour = blend(colour, edge, 0.35)  # light catching the upper lip
        image.fill(colour, (2 + inset, y + 2, wide - 4 - 2 * inset, 1))
    return image


def _glow(wide: int, tall: int, colour: tuple, strength: int) -> pygame.Surface:
    small = pygame.Surface(((wide + 32) // 4, (tall + 32) // 4), pygame.SRCALPHA)
    small.fill((*colour, 0))
    pygame.draw.rect(small, (*colour, strength), (3, 3, small.get_width() - 6, small.get_height() - 6),
                     border_radius=3)
    soft = pygame.transform.smoothscale(small, (max(1, small.get_width() // 2), max(1, small.get_height() // 2)))
    return pygame.transform.smoothscale(soft, (wide + 32, tall + 32))


def _halo(wide: int, tall: int, colour: tuple, strength: int) -> pygame.Surface:
    small = pygame.Surface((32, 32), pygame.SRCALPHA)
    for x in range(32):
        for y in range(32):
            away = ((x - 15.5) ** 2 + (y - 15.5) ** 2) ** 0.5 / 15.5
            small.set_at((x, y), (*colour, round(strength * max(0.0, 1 - away) ** 1.6)))
    return pygame.transform.smoothscale(small, (wide, tall))


def _tile(series: str) -> pygame.Surface:
    colour, texture = SERIES[series]
    shade = blend(colour, INK, 0.42)
    tile = pygame.Surface((8, 8))
    tile.fill(blend(colour, INK, 0.75) if texture == "sparse" else colour)
    for x in range(8):
        for y in range(8):
            if {"slash": (x // 2 + y // 2) % 4 == 0, "dots": x % 8 // 2 == 1 and y % 8 // 2 == 1,
                    "rows": y // 2 == 1, "columns": x // 2 == 1, "grid": x // 2 == 1 or y // 2 == 1,
                    }.get(texture, False):
                tile.set_at((x, y), shade)
            elif texture == "sparse" and x // 2 == 1 and y // 2 == 1:
                tile.set_at((x, y), colour)
    return tile
