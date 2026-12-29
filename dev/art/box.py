# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""memROMry's box art and logo, for the handheld's own menu. Drawn small, then scaled up whole."""

import random

import pygame

import rom
from memromry import ui
from memromry.platforms import CATEGORIES
from memromry.sprites import Art

SIZE, SPINE, SCALE = 144, 14, 4
FRONT = SPINE + (SIZE - SPINE) // 2         # the middle of the front of the box
SPACE = tuple(zip(CATEGORIES, (42, 13, 9, 7, 11, 8)))


def logo(art: Art) -> pygame.Surface:
    """The name with ROM picked out, and a dark outline so that it shows on any background."""
    before, name, after = art.word("mem", 1, ui.TEXT), art.word("ROM", 1, ui.INK), art.word("ry", 1, ui.TEXT)
    left = 1 + before.get_width() + 2
    wide = name.get_width() + 4
    image = pygame.Surface((left + wide + 2 + after.get_width() + 1, 14), pygame.SRCALPHA)
    image.blit(before, (1, 3))
    image.fill(ui.PINK, (left + 1, 1, wide - 2, 11))
    image.fill(ui.PINK, (left, 2, wide, 9))
    image.fill(ui.blend(ui.PINK, (255, 255, 255), 0.45), (left + 1, 1, wide - 2, 1))
    image.blit(name, (left + 2, 3))
    image.blit(after, (left + wide + 2, 3))
    return rom.outlined(image)


def box(art: Art) -> pygame.Surface:
    image = pygame.Surface((SIZE, SIZE))
    for y in range(SIZE):
        image.fill(ui.blend(ui.NIGHT, (58, 38, 104), (y // 4 * 4) / SIZE), (0, y, SIZE, 1))
    stars = random.Random(12)
    for _ in range(26):
        image.set_at((stars.randrange(SPINE + 4, SIZE - 4), stars.randrange(4, 100)),
                     stars.choice(((104, 80, 160), (150, 124, 206), (214, 150, 196))))
    glow = ui._halo(124, 104, ui.PINK, 120)
    image.blit(glow, (FRONT - 62, 26))

    name = pygame.transform.scale_by(logo(art), 2)
    image.blit(name, (FRONT - name.get_width() // 2, 7))

    ground = 118                            # ROM stands on his shelf, above a card's worth of storage
    image.fill(ui.LAVENDER, (SPINE + 12, ground, SIZE - SPINE - 24, 1))
    image.fill(ui.LINE, (SPINE + 12, ground + 1, SIZE - SPINE - 24, 2))
    happy = art.picture("rom", art.moves["happy"][0][0], 2)
    image.blit(happy, (FRONT - 44, ground - rom.FLOOR * 2))
    x = SPINE + 20
    image.fill(ui.INK, (x - 1, 125, 92, 6))
    for kind, wide in SPACE:
        image.fill(ui.SERIES[kind][0], (x, 126, wide - 1, 4))
        x += wide
    words = art.word("More room for ROMs", 1, ui.TEXT)
    image.blit(words, (FRONT - words.get_width() // 2, 134))

    image.fill(ui.LAVENDER, (0, 0, SPINE, SIZE))
    image.fill(ui.blend(ui.LAVENDER, (255, 255, 255), 0.5), (1, 0, 1, SIZE))
    image.fill(ui.LINE, (SPINE - 1, 0, 1, SIZE))
    side = pygame.transform.rotate(art.word("memROMry", 1, ui.INK), 90)
    image.blit(side, (3, SIZE // 2 - side.get_height() // 2))
    pygame.draw.rect(image, ui.INK, image.get_rect(), 1)
    return image


def draw(folder) -> None:
    """The names are the ones KNULLI's menu looks for beside memROMry.sh."""
    folder.mkdir(exist_ok=True)
    art = Art()
    pygame.image.save(pygame.transform.scale_by(box(art), SCALE), folder / "memROMry-thumb.png")
    pygame.image.save(pygame.transform.scale_by(logo(art), 8), folder / "memROMry-marquee.png")
