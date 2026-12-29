# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""Bake the pixel art into the sheets memROMry loads:  python dev/art/build.py"""

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]

import pygame

import icons
import letters
import rom

ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT / "memromry" / "art"
COLUMNS = 10


def grid(pictures: list[pygame.Surface]) -> pygame.Surface:
    wide, tall = pictures[0].get_size()
    sheet = pygame.Surface((wide * COLUMNS, tall * -(-len(pictures) // COLUMNS)), pygame.SRCALPHA)
    for index, picture in enumerate(pictures):
        sheet.blit(picture, (index % COLUMNS * wide, index // COLUMNS * tall))
    return sheet


def main() -> None:
    TARGET.mkdir(exist_ok=True)
    frames, seen, moves = [], {}, {}
    for name, steps in rom.animations().items():
        moves[name] = []
        for picture, milliseconds, lift in steps:
            key = pygame.image.tobytes(picture, "RGBA")
            if key not in seen:
                seen[key] = len(frames)
                frames.append(picture)
            moves[name].append([seen[key], milliseconds, lift])
    pygame.image.save(grid(frames), TARGET / "rom.png")
    pygame.image.save(grid([icons.draw(name) for name in icons.ICONS]), TARGET / "icons.png")
    pygame.image.save(letters.draw(), TARGET / "letters.png")
    index = {"columns": COLUMNS, "rom": {"size": [rom.W, rom.H], "moves": moves},
             "icons": {"size": [icons.SIZE] * 2, "names": list(icons.ICONS)},
             "letters": {"size": list(letters.CELL), "order": letters.ORDER}}
    (TARGET / "index.json").write_text(json.dumps(index, separators=(",", ":")) + "\n")
    import box                              # it is drawn with the sheets that were just saved
    box.draw(ROOT / "images")
    print(f"{len(frames)} pictures of ROM, {len(icons.ICONS)} icons, {len(letters.ORDER)} letters")


if __name__ == "__main__":
    main()
