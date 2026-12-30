# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""The main loop: events in, screens out."""

from __future__ import annotations

import os
from datetime import datetime

import pygame

from . import memories, pad, rom
from .pad import Pad
from .platforms import Platform
from .prefs import Prefs
from .screens import Overview, Problem, Scanning, Screen
from .sprites import Actor
from .ui import HEIGHT, WIDTH, Canvas
from .worker import Worker

KEYS = {
    pygame.K_UP: pad.UP, pygame.K_DOWN: pad.DOWN,
    pygame.K_LEFT: pad.LEFT, pygame.K_RIGHT: pad.RIGHT,
    pygame.K_PAGEUP: pad.PAGE_UP, pygame.K_PAGEDOWN: pad.PAGE_DOWN,
    pygame.K_l: pad.PAGE_UP, pygame.K_r: pad.PAGE_DOWN,
    pygame.K_a: pad.SELECT, pygame.K_RETURN: pad.SELECT,
    pygame.K_b: pad.BACK, pygame.K_ESCAPE: pad.BACK, pygame.K_BACKSPACE: pad.BACK,
    pygame.K_x: pad.SORT, pygame.K_y: pad.RESCAN,
}
REPEATS = {pad.UP, pad.DOWN, pad.LEFT, pad.RIGHT, pad.PAGE_UP, pad.PAGE_DOWN}
REPEAT_DELAY, REPEAT_EVERY, REFRESH_EVERY = 400, 90, 200      # milliseconds


class App:
    def __init__(self, platform: Platform, root: str | None = None):
        self.platform = platform
        self.root = root or platform.root
        self.running = True
        self.dirty = True
        self.data: Worker | None = None         # the results on screen
        self.first_data: Worker | None = None   # kept while looking at another card
        self.stack: list[Screen] = []
        self.pads: dict[int, Pad] = {}
        self.sticks: list = []                  # pygame closes a controller nobody holds
        self.held: dict[str, int] = {}          # action -> time of its next repeat
        self.refreshed = 0
        self.was_done = False
        self.canvas = Canvas(platform.fallback_fonts)
        self.prefs = Prefs(platform.settings)
        self.script = rom.Script()
        self.actor = Actor(self.canvas.art.moves)
        self.actor.still = self.prefs.calm
        self.shown: tuple | None = None         # the picture of ROM on screen
        self.behind: tuple | None = None        # what he is standing in front of
        self._ideas: dict[str, list] | None = None
        self.start(self.root)

    # Navigation, called by the screens ------------------------------------------------

    def start(self, root: str) -> None:
        self.worker = Worker(self.platform, root).start()
        self.push(Scanning())

    def push(self, screen: Screen) -> None:
        screen.resize(self.canvas.wide, self.canvas.tall)
        self.stack.append(screen)

    def back(self) -> None:
        self.stack.pop()
        if self.stack:
            return
        if self.first_data:                     # return to the main card without rescanning
            self.data.cancel()
            self.data, self.first_data = self.first_data, None
            self.stack = [Overview()]
            self.changed()
        else:
            self.running = False

    def rescan(self) -> None:
        if self.data:
            self.data.cancel()                  # two scans at once would only be slower
        if isinstance(self.stack[-1], Problem):
            self.stack.pop()
            self.start(self.worker.root)
        else:
            self.start(self.data.root)

    def look_at(self, root: str) -> None:
        """Show another card, keeping the current results to come back to."""
        if self.first_data and root == self.first_data.root:
            self.data.cancel()
            self.data, self.first_data = self.first_data, None
            self.stack = [Overview()]
            self.changed()
        else:
            self.start(root)

    def cancel_scan(self) -> None:
        self.worker.cancel()
        self.stack.pop()
        self.running = bool(self.stack)

    # What ROM knows --------------------------------------------------------------------

    def mood(self) -> str:
        volume = self.data.storage.volumes[0]
        return rom.mood(volume.percent, volume.free)

    def ideas(self) -> dict[str, list]:
        """Suggestions for the card on screen, worked out again only when something changes."""
        if self._ideas is None:
            data, volume = self.data, self.data.storage.volumes[0]
            self._ideas = memories.suggest(data.games, data.issues or (), self.prefs, volume.used,
                                           volume.total, datetime.now(), self.system_name)
        return self._ideas

    def changed(self) -> None:
        """An option, a protected game or the card itself changed."""
        self._ideas = None
        self.actor.still = self.prefs.calm

    # Text helpers that need to know the current library -------------------------------

    def system_name(self, folder: str) -> str:
        system = self.data.systems.get(folder)
        return system.name if system else folder

    def relative(self, path: str) -> str:
        roms = self.data.library.roms_path
        for base in (roms, self.data.root):
            if path.startswith(base + os.sep):
                return path[len(base) + 1:]
        return path

    # Input ------------------------------------------------------------------------------

    def attach(self, index: int) -> None:
        stick = pygame.joystick.Joystick(index)
        name, guid = stick.get_name(), stick.get_guid()
        mapping = pad.find_mapping(self.platform.es_input, guid, name)
        print(f"controller: {name} {guid} {'mapped' if mapping else 'using fallback map'}")
        self.pads[stick.get_instance_id()] = Pad(mapping or self.platform.pad)
        self.sticks.append(stick)

    def actions(self, event: pygame.event.Event) -> list[tuple[str, bool]]:
        if event.type in (pygame.KEYDOWN, pygame.KEYUP):
            if event.key == pygame.K_F4 and event.mod & pygame.KMOD_ALT:
                self.running = False            # KNULLI's Menu+Start shortcut
                return []
            # Some launchers also turn pad buttons into key presses; don't act on both.
            if self.pads and self.platform.fullscreen:
                return []
            action = KEYS.get(event.key)
            return [(action, event.type == pygame.KEYDOWN)] if action else []
        source = self.pads.get(getattr(event, "instance_id", None))
        if source is None:
            return []
        if event.type in (pygame.JOYBUTTONDOWN, pygame.JOYBUTTONUP):
            return source.button(event.button, event.type == pygame.JOYBUTTONDOWN)
        if event.type == pygame.JOYHATMOTION:
            return source.hat(event.hat, *event.value)
        if event.type == pygame.JOYAXISMOTION:
            return source.axis(event.axis, event.value)
        return []

    def press(self, action: str) -> None:
        if self.stack and action not in (pad.START, pad.MENU):
            self.stack[-1].handle(action, self)
            self.dirty = True

    def handle(self, event: pygame.event.Event, now: int) -> None:
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.JOYDEVICEADDED:
            self.attach(event.device_index)
        elif event.type == pygame.JOYDEVICEREMOVED:
            self.pads.pop(event.instance_id, None)
            self.held.clear()
        elif event.type in (pygame.WINDOWEXPOSED, pygame.WINDOWSIZECHANGED):
            self.dirty = True
        for action, down in self.actions(event):
            if not down:
                self.held.pop(action, None)
                continue
            self.held[action] = now + REPEAT_DELAY
            if {pad.START, pad.MENU} <= self.held.keys():
                self.running = False
            if self.running:
                self.press(action)

    # Loop -------------------------------------------------------------------------------

    def update(self, now: int) -> None:
        for action, due in list(self.held.items()):
            if action in REPEATS and now >= due:
                self.held[action] = now + REPEAT_EVERY
                self.press(action)
        if self.stack and isinstance(self.stack[-1], Scanning):
            if self.worker.library:
                self._show_results(now)
            elif self.worker.done:
                self.stack[-1] = Problem()
                self.dirty = True
        busy = self.worker if self.data is None else self.data
        if not self.worker.done or not busy.done:
            self.was_done = False
            if now - self.refreshed >= REFRESH_EVERY:
                self.refreshed, self.dirty = now, True
        elif not self.was_done:
            self.was_done = self.dirty = True
            self.changed()                      # the health check adds to the suggestions

    def _show_results(self, now: int) -> None:
        if self.data and self.worker.root != self.data.root and not self.first_data:
            self.first_data = self.data
        again = bool(self.data) and self.data.root == self.worker.root
        self.data = self.worker
        self.changed()
        self.actor.cheer(now)
        self.stack = [Overview(again)]
        self.dirty = True

    def draw(self, screen: pygame.Surface, now: int = 0) -> None:
        if screen.get_size() != self.canvas.screen:         # at the start, or a television was plugged in
            self.canvas.resize(*screen.get_size())
        self.stack[-1].resize(self.canvas.wide, self.canvas.tall)
        self.stack[-1].draw(self.canvas, self)
        self.behind = self.shown = None
        self.animate(now)
        self.show(screen)
        self.dirty = False

    def animate(self, now: int) -> bool:
        """Put the right picture of ROM on the canvas. False if it is there already."""
        if not self.canvas.cast:
            return False
        move, x, y, scale = self.canvas.cast
        self.actor.play(move, now)
        look = self.actor.look(now)
        if look == self.shown:
            return False
        surface = self.canvas.surface
        if self.behind:
            surface.blit(*self.behind)
        picture = self.canvas.art.picture("rom", look[0], scale)
        area = picture.get_rect(topleft=(x, y - look[1] * scale)).clip(surface.get_rect())
        self.behind = surface.subsurface(area).copy(), area.topleft
        surface.blit(picture, (x, y - look[1] * scale))
        self.shown = look
        return True

    def show(self, screen: pygame.Surface) -> None:
        picture = self.canvas.surface
        if picture.get_size() != screen.get_size():     # only on a screen smaller than any we lay things out for
            picture = pygame.transform.smoothscale(picture, screen.get_size())
        screen.blit(picture, (0, 0))
        pygame.display.flip()


def run(platform: Platform, root: str | None = None, size: tuple[int, int] = (WIDTH, HEIGHT)) -> None:
    """size is only for a window: a handheld always uses its whole screen."""
    # Only what is needed: starting the audio device would cost time and power.
    pygame.display.init()
    pygame.font.init()
    pygame.joystick.init()
    if platform.fullscreen:
        # The same call as the Pygame title KNULLI ships; its display driver has one mode.
        info = pygame.display.Info()
        pygame.display.set_mode((info.current_w, info.current_h))
        pygame.mouse.set_visible(False)
    else:
        pygame.display.set_mode(size, pygame.RESIZABLE)
    pygame.display.set_caption("memROMry")
    app = App(platform, root)
    try:
        while app.running:
            now = pygame.time.get_ticks()
            for event in pygame.event.get():
                app.handle(event, now)
            app.update(now)
            if app.running and app.dirty:
                app.draw(pygame.display.get_surface(), now)
            elif app.running and app.animate(now):      # only ROM moved
                app.show(pygame.display.get_surface())
            pygame.time.wait(20)
    finally:
        app.worker.cancel()
        pygame.quit()
