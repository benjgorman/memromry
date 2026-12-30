# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""Draw every screen without a window and save it as a PNG.

    python dev/screenshots.py [folder] [size]  default: docs/screenshots 640x480
"""

import os
import sys
import time
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import demo
import pygame

from memromry import pad
from memromry.app import App

from memromry.memories import KINDS
from memromry.rom import Script

DOWN, RIGHT, SELECT, BACK, SORT = pad.DOWN, pad.RIGHT, pad.SELECT, pad.BACK, pad.SORT
MOODS = ("happy", "worried", "panic", "scan", "confused", "sit-search", "sit-think", "sit-love")


def wait(app: App) -> None:
    limit = time.monotonic() + 60
    while not app.worker.done and time.monotonic() < limit:
        time.sleep(0.01)
    app.update(0)
    app.actor.once = ""                     # skip the jump, so pictures are always the same


def open_card(scenario: str) -> App:
    app = App(demo.build(scenario))
    app.script = Script(4)
    # Show the paths a handheld would show, not where the pretend card happens to be.
    base, fit = os.path.dirname(app.platform.root), app.canvas.fit
    app.canvas.fit = lambda text, *rest: fit(text.replace(base, ""), *rest)
    return app


def moods(app: App, target: Path) -> None:
    """ROM on his own, for the documentation."""
    canvas = app.canvas
    canvas.backdrop()
    for place, mood in enumerate(MOODS):
        picture = canvas.art.picture("rom", canvas.art.moves[mood][0][0], 3)
        canvas.surface.blit(picture, (14 + place % 4 * 160, 16 + place // 4 * 130))
    pygame.image.save(canvas.surface.subsurface((0, 0, 640, 280)), target / "rom.png")


def main() -> None:
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/screenshots")
    target.mkdir(parents=True, exist_ok=True)
    pygame.display.init()
    pygame.font.init()
    window = pygame.display.set_mode(demo.screen(sys.argv[2] if len(sys.argv) > 2 else "640x480"))

    def shot(app: App, name: str, *actions: str) -> None:
        for action in actions:
            app.press(action)
        app.draw(window)
        pygame.image.save(window, target / f"{name}.png")

    app = open_card("dual")
    moods(app, target)
    while not app.worker.done and app.worker.progress.files < 700:
        time.sleep(0.0005)
    shot(app, "scanning")
    wait(app)
    shot(app, "overview")
    shot(app, "systems", SELECT)
    shot(app, "files", SELECT)
    shot(app, "files-by-name", SORT)
    row = next(i for i, r in enumerate(app.stack[-1].rows) if r.name.startswith("Wandering"))
    shot(app, "multi-disc-row", *[DOWN] * row)
    shot(app, "multi-disc", SELECT)
    app.press(BACK), app.press(BACK)
    row = next(i for i, r in enumerate(app.stack[-1].rows) if r.name == "ports")
    shot(app, "ports", *[DOWN] * row, SELECT)
    shot(app, "ports-game", SELECT)
    for _ in range(3):
        app.press(BACK)
    shot(app, "largest", RIGHT, SELECT)
    shot(app, "suggestions", BACK, RIGHT, SELECT)
    for kind in KINDS:
        shot(app, f"suggestions-{kind}", SELECT)
        if kind == "forgotten":
            shot(app, "suggestions-detail", SELECT)
            app.press(BACK)
        app.press(BACK), app.press(DOWN)
    shot(app, "health", BACK, RIGHT, SELECT)
    shot(app, "health-missing", DOWN, SELECT)
    shot(app, "health-detail", SELECT)
    shot(app, "health-savings", BACK, BACK, DOWN, DOWN, SELECT)
    shot(app, "volumes", BACK, BACK, RIGHT, SELECT)
    shot(app, "options", BACK, RIGHT, SELECT)
    shot(app, "options-quiet", DOWN, SELECT)
    shot(app, "overview-quiet", BACK)
    for scenario in ("single", "full", "empty", "missing"):
        app = open_card(scenario)
        wait(app)
        shot(app, f"state-{scenario}")
        if scenario == "empty":
            shot(app, "state-no-games", SELECT)
    if window.get_size() == (640, 480):     # and how the overview looks on other handhelds
        app = open_card("dual")
        wait(app)
        for size in list(demo.SCREENS)[1:]:
            window = pygame.display.set_mode(demo.screen(size))
            shot(app, f"overview-{size}")


if __name__ == "__main__":
    main()
