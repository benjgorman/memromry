# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""Drives the real interface off screen."""

import ast
import os
import time
from pathlib import Path

import demo
import pygame
import pytest

import memromry
from memromry import pad, screens, ui
from memromry.app import App
from memromry.pad import Pad, find_mapping
from memromry.platforms import H700_PAD
from memromry.ui import FOOTER, HEIGHT, WIDTH, Canvas, printable, size_text

PACKAGE = Path(memromry.__file__).parent


@pytest.fixture(scope="module", autouse=True)
def window():
    pygame.display.init()
    pygame.font.init()
    yield pygame.display.set_mode((640, 480))
    pygame.quit()


@pytest.fixture(params=demo.SCREENS)
def any_screen(request):
    yield pygame.display.set_mode(demo.screen(request.param))
    pygame.display.set_mode((640, 480))


def finish(app):
    limit = time.monotonic() + 30
    while not app.worker.done:
        assert time.monotonic() < limit, "scan did not finish"
        time.sleep(0.005)
    app.update(0)
    return app


def press(app, *actions):
    for action in actions:
        app.press(action)
        if app.running:
            app.draw(pygame.display.get_surface())


@pytest.fixture(scope="module")
def pretend(tmp_path_factory):
    return demo.build("dual", str(tmp_path_factory.mktemp("demo")))


def snapshot(root):
    return {os.path.join(d, n): os.lstat(os.path.join(d, n))[6:9:2]      # size and modified time
            for d, dirs, files in os.walk(root) for n in dirs + files}


def test_every_screen_can_be_reached_and_drawn_without_touching_the_card(pretend, any_screen):
    before = snapshot(pretend.root)
    app = finish(App(pretend))
    seen = set()
    write = app.canvas.text

    def within_the_screen(text, x, y, *rest, right=False, centre=False, **style):
        wide = write(text, x, y, *rest, right=right, centre=centre, **style)
        left = x - wide if right else x - wide // 2 if centre else x
        assert 0 <= left and left + wide <= app.canvas.wide and 0 < y < app.canvas.tall, text
        return wide
    app.canvas.text = within_the_screen

    def explore(depth):
        seen.add(type(app.stack[-1]).__name__)
        rows = getattr(app.stack[-1], "rows", [])
        onward = pad.RIGHT if type(app.stack[-1]) is screens.Overview else pad.DOWN
        press(app, pad.SORT, pad.SORT, pad.PAGE_DOWN, pad.PAGE_UP)
        for _ in range(min(6, len(rows))):
            level = len(app.stack)
            if depth and type(app.stack[-1]) is not screens.Volumes:
                press(app, pad.SELECT)
                if len(app.stack) > level:
                    explore(depth - 1)
                    press(app, pad.BACK)
                assert len(app.stack) == level
            press(app, onward)

    explore(4)
    assert seen >= {"Overview", "Systems", "Browse", "Largest", "Health", "Issues", "Volumes", "Details",
                    "Ideas", "Suggestions", "Advice", "Options", "Kept"}
    assert snapshot(pretend.root) == before


def test_overview_sums_to_the_space_used(pretend):
    app = finish(App(pretend))
    volume = app.data.storage.volumes[0]
    shown = sum(app.data.library.usage[app.data.library.root.dev].values())
    assert 0 <= volume.used - shown < volume.total * 0.01


def test_look_at_the_other_card_and_come_back(pretend):
    app = finish(App(pretend))
    main = app.data
    press(app, pad.DOWN, pad.RIGHT, pad.SELECT, pad.DOWN, pad.DOWN, pad.SELECT)
    finish(app)
    assert app.data is not main and app.data.library.games == 3
    press(app, pad.BACK)
    assert app.running and app.data is main
    press(app, pad.BACK)
    assert not app.running


def test_rescan_picks_up_changes_and_can_be_cancelled(card):
    card.add("roms/snes/a.sfc")
    app = finish(App(card.platform))
    assert app.data.library.games == 1
    card.add("roms/snes/b.sfc")
    press(app, pad.RESCAN, pad.BACK)
    assert app.running and app.data.library.games == 1
    press(app, pad.RESCAN)
    assert finish(app).data.library.games == 2


@pytest.mark.parametrize("scenario", ["empty", "blank", "missing"])
def test_empty_and_missing_cards(tmp_path, scenario):
    app = finish(App(demo.build(scenario, str(tmp_path))))
    press(app, pad.SELECT) if scenario != "missing" else press(app)
    if scenario == "missing":
        assert isinstance(app.stack[-1], screens.Problem)
        os.makedirs(app.platform.root)
        press(app, pad.RESCAN)
        assert finish(app).data
    else:
        assert isinstance(app.stack[-1], screens.Systems) and not app.stack[-1].rows
    press(app, pad.DOWN, pad.PAGE_DOWN, pad.SORT)


# Screens of other sizes ---------------------------------------------------------------------

def test_everything_is_drawn_with_all_the_pixels_there_are():
    canvas, seen = Canvas(), {}
    for name in demo.SCREENS:
        canvas.resize(*demo.screen(name))
        seen[name] = canvas.wide, canvas.tall, canvas.zoom
        assert canvas.surface.get_size() == demo.screen(name) and canvas.unit == 2 * canvas.zoom
    assert seen == {"640x480": (640, 480, 1), "720x480": (720, 480, 1), "720x720": (720, 720, 1),
                    "1024x768": (683, 512, 1.5), "1280x720": (853, 480, 1.5)}
    for screen in ((480, 320), (320, 240), (800, 480), (1240, 1080), (1920, 1080), (480, 640)):
        canvas.resize(*screen)
        assert canvas.wide >= WIDTH and canvas.tall >= HEIGHT
        assert abs(canvas.wide / canvas.tall / (screen[0] / screen[1]) - 1) < 0.005
        assert canvas.surface.get_size() == screen or min(screen[0] / WIDTH, screen[1] / HEIGHT) < 1


def test_nothing_is_left_black(pretend, any_screen):
    app = finish(App(pretend))
    any_screen.fill((255, 0, 255))
    app.draw(pygame.display.get_surface())
    wide, tall = any_screen.get_size()
    edge = [any_screen.get_at((x, y))[:3] for x in range(0, wide, 7) for y in (0, tall - 1)]
    edge += [any_screen.get_at((x, y))[:3] for y in range(0, tall, 7) for x in (0, wide - 1)]
    assert not {(0, 0, 0), (255, 0, 255)} & set(edge)


def test_the_overview_never_overlaps_itself(pretend, any_screen):
    app = finish(App(pretend))
    panels, draw = [], app.canvas.panel
    app.canvas.panel = lambda rect, *rest: (panels.append(pygame.Rect(rect)), draw(rect, *rest))
    app.draw(pygame.display.get_surface())
    slots = panels[-6:]
    assert all(slot.collidelist(slots[:place]) < 0 for place, slot in enumerate(slots))
    assert all(slot.right <= app.canvas.wide - 10 and slot.bottom < app.canvas.tall - FOOTER for slot in slots)
    home = next(p for p in panels if p.left == 10 and p.width == app.canvas.wide - 20)
    assert home.collidelist(slots) < 0


def test_a_screen_that_changes_size_keeps_its_place(pretend):
    app = finish(App(pretend))
    try:
        pygame.display.set_mode((720, 720))
        press(app, pad.RIGHT, pad.SELECT, *[pad.DOWN] * 10)
        files = app.stack[-1]
        assert files.visible == 11 and files.first == 0
        pygame.display.set_mode((1280, 720))    # a television was plugged in
        app.draw(pygame.display.get_surface())
        assert files.visible == 7 and files.cursor == 10 and files.first == 4
        press(app, pad.SELECT)
        lines = app.stack[-1].lines
        pygame.display.set_mode((640, 480))
        app.draw(pygame.display.get_surface())
        assert app.stack[-1].lines is not lines
        assert max(app.canvas.width(line) for line, _ in app.stack[-1].lines) <= 640 - 2 * ui.MARGIN - 16
    finally:
        pygame.display.set_mode((640, 480))


def test_cursor_stays_in_view():
    class Plain(screens.ListScreen):
        sorts = ()
    view = Plain(list(range(30)))
    for action, cursor in ((pad.UP, 0), (pad.PAGE_DOWN, 7), (pad.DOWN, 8), (pad.PAGE_UP, 1),
                           *[(pad.PAGE_DOWN, None)] * 9, (pad.DOWN, 29), (pad.UP, 28)):
        view.handle(action, None)
        assert cursor in (None, view.cursor)
        assert view.first <= view.cursor < view.first + view.visible
        assert 0 <= view.first <= 30 - view.visible


# Controls ---------------------------------------------------------------------------------

def event(kind, **values):
    return pygame.event.Event(kind, values)


def test_rg35xx_h_buttons(card):
    app = finish(App(card.platform))
    app.pads[0] = Pad(H700_PAD)
    down = pygame.JOYBUTTONDOWN
    expected = {3: pad.SELECT, 4: pad.BACK, 5: pad.RESCAN, 6: pad.SORT, 7: pad.PAGE_UP,
                8: pad.PAGE_DOWN, 13: pad.PAGE_UP, 14: pad.PAGE_DOWN}
    assert app.pads[0].hat(0, -1, 0) == [(pad.LEFT, True)]
    assert app.pads[0].hat(0, 1, 0) == [(pad.LEFT, False), (pad.RIGHT, True)]
    assert app.pads[0].hat(0, 0, 0) == [(pad.RIGHT, False)]
    for button, action in expected.items():
        assert app.actions(event(down, instance_id=0, button=button)) == [(action, True)]
    assert app.actions(event(down, instance_id=0, button=9)) == []
    hat = pygame.JOYHATMOTION
    assert app.actions(event(hat, instance_id=0, hat=0, value=(0, 1))) == [(pad.UP, True)]
    assert app.actions(event(hat, instance_id=0, hat=0, value=(0, -1))) == [(pad.UP, False),
                                                                           (pad.DOWN, True)]
    axis = pygame.JOYAXISMOTION
    assert app.actions(event(axis, instance_id=0, axis=1, value=0.9)) == []    # already held
    assert app.actions(event(axis, instance_id=0, axis=1, value=0.1)) == [(pad.DOWN, False)]


def test_holding_a_direction_repeats_and_letting_go_stops(card):
    for number in range(20):
        card.add(f"roms/snes/{number:02}.sfc", 10)
    app = finish(App(card.platform))
    press(app, pad.SELECT, pad.SELECT)
    app.handle(event(pygame.KEYDOWN, key=pygame.K_DOWN, mod=0), 0)
    app.update(300)
    assert app.stack[-1].cursor == 1
    app.update(400)
    app.update(490)
    assert app.stack[-1].cursor == 3
    app.handle(event(pygame.KEYUP, key=pygame.K_DOWN, mod=0), 500)
    app.update(5000)
    assert app.stack[-1].cursor == 3


def test_firmware_shortcuts_exit(card):
    app = finish(App(card.platform))
    app.handle(event(pygame.KEYDOWN, key=pygame.K_F4, mod=pygame.KMOD_LALT), 0)
    assert not app.running
    app = finish(App(card.platform))
    app.pads[0] = Pad(H700_PAD)
    app.handle(event(pygame.JOYBUTTONDOWN, instance_id=0, button=11), 0)
    assert app.running
    app.handle(event(pygame.JOYBUTTONDOWN, instance_id=0, button=10), 0)
    assert not app.running


def test_button_map_comes_from_the_firmware(tmp_path):
    guid = "19000000010000000100000000010000"
    config = tmp_path / "es_input.cfg"
    config.write_text(f"""<inputList>
      <inputConfig type="joystick" deviceName="gpio-keys" deviceGUID="{guid}">
        <input name="a" type="button" id="9" value="1"/></inputConfig>
      <inputConfig type="joystick" deviceName="Anbernic RG35XX-H Controller" deviceGUID="{guid}">
        <input name="a" type="button" id="3" value="1" code="304"/></inputConfig></inputList>""")
    with_checksum = guid[:4] + "c3ea" + guid[8:]
    found = find_mapping([str(tmp_path / "none"), str(config)], with_checksum,
                         "Anbernic RG35XX-H Controller")
    assert found == {"a": ("button", 3, 1)}
    assert find_mapping([str(config)], with_checksum, "Unknown") == {"a": ("button", 9, 1)}
    assert find_mapping([str(config)], "03" * 16, "Unknown") is None


# Presentation ------------------------------------------------------------------------------

def luminance(colour):
    parts = [c / 255 for c in colour]
    parts = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


@pytest.mark.parametrize("ink, paper", [
    *((ink, paper) for ink in (ui.TEXT, ui.DIM, ui.MINT, ui.PINK, ui.LAVENDER, ui.WARN)
      for paper in (ui.NIGHT, ui.DUSK, ui.PANEL, ui.PANEL_LIT)),
    (ui.TEXT, ui.CHOSEN_LIT), (ui.DIM, ui.CHOSEN_LIT), (ui.WARN, ui.CHOSEN_LIT),
    (ui.TEXT, (62, 45, 108)), (ui.INK, ui.PINK), (ui.INK, ui.LAVENDER)])
def test_text_contrast_meets_wcag_aaa(ink, paper):
    light, dark = sorted((luminance(ink), luminance(paper)), reverse=True)
    assert (light + 0.05) / (dark + 0.05) >= 7


def test_each_category_has_its_own_texture():
    textures = [texture for _, texture in ui.SERIES.values()]
    assert len(set(textures)) == len(textures)


def test_sizes_match_the_label_on_the_card():
    assert [size_text(n) for n in (0, 999, 1000, 131_072, 999_600, 128_000_000_000, 2_000_000_000_000)] \
        == ["0 B", "999 B", "1.0 KB", "131 KB", "1.0 MB", "128 GB", "2.0 TB"]


def test_awkward_names_are_drawn():
    canvas = Canvas()
    for name in ("bad\udcff\x00\n", "\u6771\u4eac" * 40, "", "x" * 300):
        assert canvas.width(canvas.fit(name, 200)) <= 200
        canvas.text(name, 0, 20)
        assert all(canvas.width(line) <= 200 for line in canvas.wrap(name, 200))
    assert printable("a\x00b") == "a?b"
    assert canvas.fit("Long Game Name (USA) (Disc 2).chd", 260).endswith("2).chd")


# Promises ----------------------------------------------------------------------------------

def test_the_package_contains_no_code_that_writes_or_uses_the_network():
    changes = {"remove", "unlink", "rename", "replace", "rmdir", "removedirs", "mkdir", "makedirs",
               "truncate", "chmod", "chown", "link", "symlink", "utime", "system", "write"}
    for path in PACKAGE.glob("*.py"):
        settings = path.name == "prefs.py"      # the one module that saves anything, and only its own file
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [a.name for a in node.names] + [getattr(node, "module", "") or ""]
                assert not {n.split(".")[0] for n in names} & {
                    "socket", "urllib", "http", "requests", "subprocess", "shutil", "ssl"}, path
            if not isinstance(node, ast.Call):
                continue
            if isinstance(node.func, ast.Name) and node.func.id == "open":
                mode = node.args[1].value if len(node.args) > 1 else "r"
                assert mode in ("r", "rb") or settings and mode == "w", path
            if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) \
                    and node.func.value.id == "os":
                allowed = {"makedirs", "replace"} if settings else set()
                assert node.func.attr not in changes - allowed, (path, node.func.attr)


def test_firmware_paths_live_only_in_platforms():
    for path in PACKAGE.glob("*.py"):
        if path.name != "platforms.py":
            text = path.read_text()
            assert "/userdata" not in text and "/usr/share" not in text, path
