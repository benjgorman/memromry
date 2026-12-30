# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""ROM himself: his lines, his moods and his animations."""

import demo
import pygame
import pytest
from test_app import any_screen, finish, press, window               # noqa: F401  (fixtures)

from memromry import memories, pad, rom, screens
from memromry.app import App
from memromry.sprites import Actor, Art
from memromry.ui import BODY, BUBBLE_TEXT, HEIGHT, SMALL, Canvas

FACTS = {"system": "PlayStation Portable", "share": "100%", "size": "99.9 GB"}
SPOKEN_LARGE = {"roomy", "filling", "critical", "no-games", "scanned"}


@pytest.fixture(scope="module")
def pretend(tmp_path_factory):
    return demo.build("dual", str(tmp_path_factory.mktemp("demo")))


@pytest.mark.parametrize("screen", demo.SCREENS)
def test_every_line_fits_its_bubble(screen):
    canvas = Canvas()
    canvas.resize(*demo.screen(screen))
    size = min(6, 4 + (canvas.tall - HEIGHT) // 120)                    # ROM's on the overview
    large, small = canvas.wide - 18 - 89 * size // 2 - 24, canvas.wide - 148
    assert small >= BUBBLE_TEXT
    for situation, lines in rom.LINES.items():
        for line in lines:
            text = line.format(**FACTS)
            if situation in SPOKEN_LARGE:
                assert len(canvas.wrap(text, large, BODY)) <= (2 if size < 6 else 3), text
            elif situation in ("scanning", "error"):
                assert len(canvas.wrap(text, 520 - 24, BODY)) == 1, text
            else:
                assert len(canvas.wrap(text, small, SMALL)) == 1, text


@pytest.mark.parametrize("screen", demo.SCREENS)
def test_a_long_system_name_never_overflows(screen):
    canvas = Canvas()
    canvas.resize(*demo.screen(screen))
    width = canvas.width
    script = rom.Script(2)
    for name in ("Super Nintendo Entertainment System", "Neo Geo Pocket Color " * 3):
        for _ in range(20):
            line = script.line("systems", lambda text: width(text, SMALL) <= BUBBLE_TEXT, system=name)
            assert line and width(line, SMALL) <= BUBBLE_TEXT


def test_every_situation_has_lines_and_a_picture():
    moves = Art().moves
    assert {*rom.STANDING.values(), *rom.SITTING.values(), "jump"} <= moves.keys()
    assert {*rom.STANDING, *rom.SITTING, *memories.KINDS, *screens.HEALTH} <= rom.LINES.keys()
    assert all(len(set(lines)) == len(lines) >= 2 for lines in rom.LINES.values())
    # Some lines need a fact, so each pool must have one that does not.
    assert all(any(not rom.needs(line) for line in lines) for lines in rom.LINES.values())


def test_lines_do_not_repeat_until_all_are_used():
    script = rom.Script(1)
    lines = [script.line("roomy") for _ in rom.LINES["roomy"]]
    assert sorted(lines) == sorted(rom.LINES["roomy"])
    assert script.line("largest", size="") and script.line("nonsense") == ""
    assert all("{" not in script.line("largest") for _ in range(20))


@pytest.mark.parametrize("percent, free, mood", [
    (0, 9e9, "roomy"), (79, 9e9, "roomy"), (80, 9e9, "filling"), (95, 9e9, "critical"),
    (40, 9e8, "critical")])
def test_moods_follow_the_space_left(percent, free, mood):
    assert rom.mood(percent, free) == mood


def test_he_jumps_once_then_settles():
    actor = Actor(Art().moves)
    actor.play("happy", 0)
    actor.cheer(0)
    assert max(actor.look(now)[1] for now in range(0, 600, 20)) > 0
    assert all(actor.look(now)[1] == 0 for now in range(5000, 9000, 20))


def test_reduced_motion_holds_one_picture():
    actor = Actor(Art().moves)
    actor.still = True
    for move in actor.moves:
        actor.play(move, 0)
        actor.cheer(0)
        assert len({actor.look(now) for now in range(0, 8000, 50)}) == 1


def test_animation_redraws_only_rom(pretend, any_screen):               # noqa: F811
    app = finish(App(pretend))
    screen = pygame.display.get_surface()
    app.actor.once = ""
    app.draw(screen, 0)
    first = app.canvas.surface.copy()
    x, y, scale = app.canvas.cast[1:]
    area = pygame.Rect(x, y - 20 * scale, 44 * scale, 60 * scale)
    first.fill((0, 0, 0), area)
    moved = 0
    for now in range(50, 6000, 50):
        moved += app.animate(now)
        rest = app.canvas.surface.copy()
        rest.fill((0, 0, 0), area)              # everything except ROM is exactly as it was
        assert pygame.image.tobytes(rest, "RGB") == pygame.image.tobytes(first, "RGB")
    assert 0 < moved < 119


def test_he_speaks_once_per_screen(pretend):
    app = finish(App(pretend))
    press(app, pad.SELECT)
    line = app.stack[-1]._line
    press(app, pad.DOWN, pad.DOWN, pad.SORT, pad.UP)
    assert line and app.stack[-1]._line == line


def test_comments_can_be_turned_off(pretend):
    app = finish(App(pretend))
    app.prefs.chatty = False
    said = []
    app.canvas.bubble = lambda *_: said.append(1)
    press(app, pad.SELECT, pad.SELECT, pad.BACK, pad.BACK, pad.RIGHT, pad.RIGHT, pad.SELECT)
    assert not said


def test_protecting_and_dismissing_from_the_suggestions(tmp_path):
    app = finish(App(demo.build("dual", str(tmp_path))))
    kind = next(k for k in memories.KINDS if k != memories.PRECIOUS and len(app.ideas()[k]) > 2)
    press(app, pad.RIGHT, pad.RIGHT, pad.SELECT, *[pad.DOWN] * memories.KINDS.index(kind), pad.SELECT)
    listed = app.stack[-1]
    first, second = (row.game.key for row in listed.rows[:2])
    press(app, pad.SORT)                        # X dismisses the first
    assert first in app.prefs.dismissed and listed.rows[0].game.key == second
    press(app, pad.SELECT, pad.SELECT)          # open the next and protect it
    assert second in app.prefs.protected
    press(app, pad.BACK)
    assert not {first, second} & {row.game.key for row in listed.rows}
    # Both are still remembered the next time, and can be put back from the options.
    again = finish(App(app.platform))
    assert first in again.prefs.dismissed and second in again.prefs.protected
    press(again, *[pad.RIGHT] * 5, pad.SELECT, pad.DOWN, pad.DOWN, pad.SELECT, pad.SELECT)
    assert not again.prefs.protected


def test_a_game_can_be_protected_while_browsing(tmp_path):
    app = finish(App(demo.build("dual", str(tmp_path))))
    press(app, pad.SELECT, pad.SELECT, pad.SELECT)
    details = app.stack[-1]
    assert isinstance(details, screens.Details) and details.key
    press(app, pad.SELECT)
    assert details.key in app.prefs.protected
    press(app, pad.SELECT)
    assert not app.prefs.protected
