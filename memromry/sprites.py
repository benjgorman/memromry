# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""Loads the pixel art and works out which picture of ROM to show. Always scaled in whole steps."""

from __future__ import annotations

import json
import os
from functools import lru_cache

import pygame

ART = os.path.join(os.path.dirname(__file__), "art")
SPACE = 3                               # width of a space in the pixel lettering


class Art:
    def __init__(self) -> None:
        with open(os.path.join(ART, "index.json"), "rb") as handle:
            self.index = json.load(handle)
        self._sheets = {name: pygame.image.load(os.path.join(ART, f"{name}.png"))
                        for name in ("rom", "icons", "letters")}
        self.moves = self.index["rom"]["moves"]
        self._letters: dict[str, pygame.Surface] = {}
        wide, tall = self.index["letters"]["size"]
        for place, letter in enumerate(self.index["letters"]["order"]):
            cell = self._sheets["letters"].subsurface((place * wide, 0, wide, tall))
            self._letters[letter] = cell.subsurface((0, 0, cell.get_bounding_rect().right, tall))
        self.picture = lru_cache(maxsize=96)(self._picture)
        self.word = lru_cache(maxsize=96)(self._word)

    def _picture(self, sheet: str, number: int, scale: int) -> pygame.Surface:
        wide, tall = self.index[sheet]["size"]
        columns = self.index["columns"]
        cell = self._sheets[sheet].subsurface((number % columns * wide, number // columns * tall, wide, tall))
        return ready(pygame.transform.scale_by(cell, scale))

    def icon(self, name: str, scale: int = 2) -> pygame.Surface:
        return self.picture("icons", self.index["icons"]["names"].index(name), scale)

    def can_write(self, text: str) -> bool:
        return all(letter == " " or letter in self._letters for letter in text)

    def _word(self, text: str, scale: int, colour: tuple) -> pygame.Surface:
        """Text in memROMry's own lettering. Capitals are 7 pixels tall, times the scale."""
        widths = [SPACE if c == " " else self._letters[c].get_width() for c in text]
        image = pygame.Surface((max(1, sum(widths) + len(text) - 1), self.index["letters"]["size"][1]),
                               pygame.SRCALPHA)
        x = 0
        for letter, wide in zip(text, widths):
            if letter != " ":
                image.blit(self._letters[letter], (x, 0))
            x += wide + 1
        image.fill((*colour, 255), special_flags=pygame.BLEND_RGBA_MULT)
        return ready(pygame.transform.scale_by(image, scale))


def ready(image: pygame.Surface) -> pygame.Surface:
    """Match the display's own format, which makes drawing quicker."""
    return image.convert_alpha() if pygame.display.get_surface() else image


class Actor:
    """Plays ROM's animations. A move can be played once and then settle into another."""

    def __init__(self, moves: dict[str, list]):
        self.moves = moves
        self.still = False                  # reduced motion: hold the first picture
        self.name = ""
        self.started = 0
        self.once = ""

    def play(self, name: str, now: int) -> None:
        if name != self.name:
            self.name, self.started = name, now

    def cheer(self, now: int) -> None:
        if not self.still:
            self.once, self.started = "jump", now

    def look(self, now: int) -> tuple[int, int]:
        """(picture number, height off the ground) at this moment."""
        steps = self.moves[self.once or self.name]
        if self.still:
            return steps[0][0], steps[0][2]
        total = sum(step[1] for step in steps)
        passed = max(0, now - self.started)
        if self.once and passed >= total:
            self.once, self.started = "", now
            return self.look(now)
        passed %= total
        for picture, milliseconds, lift in steps:
            if passed < milliseconds:
                return picture, lift
            passed -= milliseconds
        return steps[-1][0], steps[-1][2]
