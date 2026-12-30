# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""The screens. Each one draws itself and answers button presses; none of them read the card."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any

from . import HOME_PAGE, __author__, __version__, memories, pad, rom
from .games import DISC_TYPES, MISSING, PARTIAL, TOP_LEVEL_ONLY
from .health import COMPRESS, EMPTY, Issue
from .library import Entry, File, Folder, extension
from .memories import COMPRESSED, FORGOTTEN, HEAVY, PRECIOUS, QUESTIONABLE, Suggestion
from .platforms import ART, BIOS, CATEGORIES, CATEGORY_LABELS, SAVES
from .ui import (BODY, BUBBLE_TEXT, CHOSEN, CHOSEN_LIT, DIM, FOOTER, HEADER, HEIGHT, INK, LAVENDER,
                 LINE, MARGIN, MINT, PINK, SMALL, TEXT, WARN, WIDTH, Canvas, count_text, size_text)
from .volumes import Volume

if TYPE_CHECKING:
    from .app import App

SORTS = ("size", "name", "files")

HEALTH = {
    EMPTY: ("Empty game files", "They hold no data, so they cannot run",
            "Copy the game again from your own backup."),
    MISSING: ("Missing disc files", "Named by a CUE, GDI or M3U but not found",
              "Copy the missing file into place, or correct the name inside the list."),
    PARTIAL: ("Possibly incomplete", "Cut short, or left by an interrupted copy",
              "Compare it with your own backup and copy it again if the sizes differ."),
    COMPRESS: ("Space you could save", "Uncompressed disc images",
               "Convert a copy on a computer and test it before removing the original. "
               "The figure is an estimate made by compressing small samples of the image."),
}

IDEAS = {       # title, what is in it, what an empty list means, what to do
    FORGOTTEN: ("Forgotten memories", "Big games you haven't played for ages",
                "No big game has a play date more than six months old. Games with no play "
                "history are left out, because that proves nothing.",
                "If you won't miss it, keep a copy on a computer and take it off this card."),
    QUESTIONABLE: ("Questionable memories", "Big games with poor ratings",
                   "No big game has a rating of 2.5 out of 5 or less. Unrated games are left out.",
                   "Ratings are other people's opinions. If you agree, keep a copy on a computer "
                   "and take it off this card."),
    HEAVY: ("Heavy memories", "Games taking more than their share",
            "No game stands out as unusually large.",
            "If you need the room, keep a copy on a computer and take it off this card."),
    COMPRESSED: ("Compressed memories", "Discs that could shrink, losing nothing",
                 "No disc game here would shrink enough to be worth the effort.",
                 "On a computer, convert a copy with chdman and test it before you swap it in. "
                 "The saving is estimated from small samples of the disc."),
    PRECIOUS: ("Precious memories", "Favourites, regulars and games with saves",
               "Nothing here yet. Mark a favourite in the game menu, or protect a game here.", ""),
}


class Screen:
    """remark() asks what the situation is, and only finds ROM a new line when that changes."""
    _situation = None
    _line = ""
    _move = ""
    wide, tall = WIDTH, HEIGHT              # the canvas it will be drawn on

    def resize(self, wide: int, tall: int) -> None:
        self.wide, self.tall = wide, tall

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        return "details", {}

    def remark(self, app: App) -> tuple[str, str]:
        """What ROM says here, and how he sits while saying it."""
        situation, facts = self.voice(app)
        if situation != self._situation:
            self._situation = situation
            self.react(app, situation, **facts)
        return (self._line if app.prefs.chatty else ""), self._move

    def react(self, app: App, situation: str, **facts: str) -> None:
        def fits(line: str) -> bool:            # a system's name can be long
            return not facts or app.canvas.width(line, SMALL) <= BUBBLE_TEXT
        self._line = app.script.line(situation, fits, **facts)
        self._move = rom.SITTING.get(situation) or rom.SITTING[app.mood()]

    def handle(self, action: str, app: App) -> None:
        if action == pad.BACK:
            app.back()
        elif action == pad.RESCAN:
            app.rescan()

    def draw(self, canvas: Canvas, app: App) -> None:
        raise NotImplementedError


class ListScreen(Screen):
    """A list with a cursor. Rows never move under the cursor except when sorting."""
    title = ""
    row_height = 52
    top = HEADER + 6
    sorts: tuple[str, ...] = ()
    empty = ("Nothing here", "")
    select_label = "Open"

    def __init__(self, rows: list[Any]):
        self.rows = rows
        self.cursor = 0
        self.first = 0
        self.sort = 0
        if self.sorts:
            self._sort()

    def resize(self, wide: int, tall: int) -> None:
        changed = tall != self.tall
        super().resize(wide, tall)
        if changed:
            self.move(0)                    # keep the cursor in view

    @property
    def visible(self) -> int:
        return (self.tall - FOOTER - self.top) // self.row_height

    def key(self, row: Any, sort: str) -> Any:
        raise NotImplementedError

    def _sort(self) -> None:
        self.rows.sort(key=lambda row: self.key(row, self.sorts[self.sort]))

    def handle(self, action: str, app: App) -> None:
        if action == pad.SORT and len(self.sorts) > 1:
            self.sort = (self.sort + 1) % len(self.sorts)
            self._sort()
            self.cursor = self.first = 0
        elif action == pad.SELECT and self.rows:
            self.open(self.rows[self.cursor], app)
        elif action in (pad.UP, pad.DOWN, pad.PAGE_UP, pad.PAGE_DOWN):
            step = {pad.UP: -1, pad.DOWN: 1, pad.PAGE_UP: -self.visible,
                    pad.PAGE_DOWN: self.visible}[action]
            self.move(step)
        else:
            super().handle(action, app)

    def move(self, step: int) -> None:
        self.cursor = max(0, min(len(self.rows) - 1, self.cursor + step))
        if abs(step) > 1:
            self.first += step
        self.first = max(self.cursor - self.visible + 1, min(self.first, self.cursor))
        self.first = max(0, min(self.first, len(self.rows) - self.visible))

    def open(self, row: Any, app: App) -> None:
        pass

    def heading(self, app: App) -> tuple[str, str]:
        note = f"by {self.sorts[self.sort]}" if self.sorts else ""
        return self.title, note

    def hints(self) -> list[tuple[str, str]]:
        hints = [("A", self.select_label)] if self.rows else []
        hints.append(("B", "Back"))
        if len(self.sorts) > 1 and self.rows:
            hints.append(("X", "Sort"))
        hints.append(("Y", "Rescan"))
        if len(self.rows) > self.visible:
            hints.append(("L1 R1", "Page"))
        return hints

    def draw(self, canvas: Canvas, app: App) -> None:
        canvas.header(*self.heading(app), *self.remark(app))
        place = f"{self.cursor + 1}/{len(self.rows)}" if len(self.rows) > self.visible else ""
        canvas.footer(self.hints(), place)
        if not self.rows:
            canvas.message(*self.empty)
            return
        y = self.top + (self.cursor - self.first) * self.row_height
        highlight(canvas, (14, y, canvas.wide - 28, self.row_height - 3))
        for line, row in enumerate(self.rows[self.first:self.first + self.visible]):
            self.draw_row(canvas, app, row, self.top + line * self.row_height,
                          self.first + line == self.cursor)

    def draw_row(self, canvas: Canvas, app: App, row: Any, y: int, chosen: bool) -> None:
        raise NotImplementedError

    def item(self, canvas: Canvas, y: int, chosen: bool, icon: str, name: str, value: str,
             detail: str, share: float | None = None, under: str = "") -> None:
        """The shared row layout: an inventory slot, name and size, then a caption and a bar."""
        middle = y + (self.row_height - 3) // 2
        canvas.panel((20, middle - 20, 40, 40), INK, (38, 27, 70), PINK if chosen else LINE)
        canvas.icon(icon, 24, middle - 16)
        x, right = 70, canvas.wide - 26
        used = canvas.text(value, right, middle - 10, BODY, TEXT, True, right=True)
        canvas.text(canvas.fit(name, right - used - 16 - x, BODY, chosen), x, middle - 10, BODY,
                    TEXT, chosen)
        bar = 150
        if share is not None:
            canvas.meter(right - bar, middle + 8, bar, 8, share, chosen)
        elif under:
            bar = canvas.text(under, right, middle + 12, SMALL, DIM, right=True)
        room = right - x - (bar + 16 if share is not None or under else 0)
        canvas.text(canvas.fit(detail, room, SMALL), x, middle + 12, SMALL, DIM)


def highlight(canvas: Canvas, rect: tuple[int, int, int, int]) -> None:
    """The selected item: a glowing border, a lighter panel and an arrow, plus bold text."""
    x, y, _, tall = rect
    canvas.glow(rect)
    canvas.panel(rect, CHOSEN_LIT, CHOSEN, PINK)
    for step in range(4):
        half = 8 - step * 2
        canvas.box((x - 10 + step * 2, y + tall // 2 - half, 2, half * 2), PINK)


def icon_for(item: Folder | Entry | File) -> str:
    """The picture that goes with a system, folder or file."""
    if isinstance(item, Folder):
        if item.launcher or item.name in TOP_LEVEL_ONLY and item.zone == "system":
            return "systems"
        if item.zone != "system":
            return {ART: "art", SAVES: "save"}.get(item.zone, "cart" if item.is_game else "folder")
        if any(f.launcher for f in item.folders):
            return "systems"
        entries = [e for e in item.entries if e.game]
        return icon_for(max(entries, key=lambda e: e.size)) if entries else "folder"
    file = item.files[0] if isinstance(item, Entry) else item
    if file.category in (ART, SAVES, BIOS):
        return {ART: "art", SAVES: "save", BIOS: "options"}[file.category]
    if isinstance(item, File) and item.type in ("bin", "img"):      # part of a disc, or a cartridge?
        item = next((e for e in file.folder.entries if file in e.files), item)
    if any(f.type in DISC_TYPES for f in (item.files if isinstance(item, Entry) else (item,))):
        return "disc"
    if isinstance(item, Entry):
        return "systems" if item.game and file.type == "sh" else "cart" if item.game else "file"
    return "systems" if _game_of(file) else "cart" if file.category == "games" else "file"


# Before there is anything to show --------------------------------------------------------------

class Scanning(Screen):
    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        return "scanning", {}

    def react(self, app: App, situation: str, **facts: str) -> None:
        self._line = app.script.line(situation)

    def handle(self, action: str, app: App) -> None:
        if action == pad.BACK:
            app.cancel_scan()

    def draw(self, canvas: Canvas, app: App) -> None:
        progress = app.worker.progress
        middle, down = canvas.wide // 2, (canvas.tall - HEIGHT) // 2
        canvas.backdrop()
        canvas.footer([("B", "Cancel")])
        canvas.halo(middle, down + 170, 420, 300)
        canvas.rom("scan", middle, down + 272, 5)
        if line := self.remark(app)[0]:
            canvas.bubble(line, (middle - 260, down + 20, 520, 36), "down", BODY)
        canvas.box((middle - 120, down + 272, 240, 2), LAVENDER)
        canvas.box((middle - 120, down + 274, 240, 4), LINE)
        canvas.pixels("Reading your card", middle, down + 304, 2, TEXT, centre=True)
        storage = app.worker.storage
        if storage and storage.volumes[0].used:
            share = min(1.0, progress.bytes / storage.volumes[0].used)
            left = middle - 204
            canvas.panel((left, down + 324, 408, 28), INK, INK, LAVENDER)
            for block in range(round(share * 32)):
                canvas.box((left + 6 + block * 12 + block // 4, down + 330, 10, 16),
                           (255, 143 + block * 3, 190 + block))
        label = progress.label and getattr(app.worker.systems.get(progress.label), "name", progress.label)
        canvas.text(canvas.fit(label or "Getting ready", 400), middle, down + 372, BODY, TEXT, centre=True)
        canvas.text(f"{count_text(progress.files, 'file')}, {size_text(progress.bytes)} so far",
                    middle, down + 396, SMALL, DIM, centre=True)
        canvas.text("memROMry never changes your games.", middle, down + 422, SMALL, DIM, centre=True)


class Problem(Screen):
    def react(self, app: App, situation: str, **facts: str) -> None:
        self._line = app.script.line("error")

    def handle(self, action: str, app: App) -> None:
        if action == pad.BACK:
            app.cancel_scan()
        elif action in (pad.RESCAN, pad.SELECT):
            app.rescan()

    def draw(self, canvas: Canvas, app: App) -> None:
        canvas.backdrop()
        canvas.footer([("Y", "Try again"), ("B", "Back" if app.data else "Exit")])
        middle, down = canvas.wide // 2, (canvas.tall - HEIGHT) // 2
        canvas.halo(middle, down + 150, 380, 280)
        canvas.rom("confused", middle, down + 254, 5)
        if line := self.remark(app)[0]:
            canvas.bubble(line, (middle - 260, down + 10, 520, 36), "down", BODY)
        canvas.message("Storage not available",
                       f"{app.worker.error}. Check that the card is inserted, then try again.", down + 286)
        canvas.text(canvas.fit(app.worker.root, canvas.wide - 2 * MARGIN, SMALL), middle, down + 420, SMALL, DIM,
                    centre=True)


# The overview ------------------------------------------------------------------------------------

class Overview(Screen):
    """ROM at home, the state of the card, and six slots to choose from."""
    rows = ("systems", "largest", "ideas", "health", "volumes", "options")
    COLUMNS = 3

    def __init__(self, again: bool = False):
        self.cursor = 0
        self.again = again                  # shown after a rescan
        self.biggest: int | None = None

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        if not app.data.library.games:
            return "no-games", {}
        return "scanned" if self.again else app.mood(), {}

    def handle(self, action: str, app: App) -> None:
        step = {pad.LEFT: -1, pad.RIGHT: 1, pad.UP: -self.COLUMNS, pad.DOWN: self.COLUMNS}.get(action)
        if step is None:
            if action == pad.SELECT:
                self.open(self.rows[self.cursor], app)
            else:
                super().handle(action, app)
        elif 0 <= self.cursor + step < len(self.rows):
            self.cursor += step

    def open(self, row: str, app: App) -> None:
        data = app.data
        app.push({"systems": lambda: Systems(data.library.systems),
                  "largest": lambda: Largest(data.library.largest()),
                  "ideas": Ideas, "health": Health, "options": Options,
                  "volumes": lambda: Volumes(data.storage.volumes)}[row]())

    def draw(self, canvas: Canvas, app: App) -> None:
        volume = app.data.storage.volumes[0]
        canvas.backdrop()
        canvas.footer([("A", "Open"), ("B", "Back" if app.first_data else "Exit"), ("Y", "Rescan")])
        self._draw_name(canvas)
        canvas.text(f"{volume.card}  {volume.filesystem}".strip(), canvas.wide - 16, 21, SMALL, DIM, right=True)
        # On a taller screen ROM grows, in whole steps, and everything under him moves down.
        size = min(6, 4 + (canvas.tall - HEIGHT) // 120)
        ground, middle, left = 26 + 38 * size, 23 * size, 89 * size // 2
        canvas.panel((10, 42, canvas.wide - 20, ground + 80))
        canvas.halo(middle, ground - 66, 44 * size, 40 * size)
        ledge = 33 * size
        canvas.box((middle - ledge // 2, ground, ledge, 2), LAVENDER)
        canvas.box((middle - ledge // 2, ground + 2, ledge, 4), LINE)
        line, _ = self.remark(app)
        canvas.rom(rom.STANDING[self._situation if self._situation != "scanned" else app.mood()],
                   middle, ground, size)
        top = 51
        if line:
            canvas.bubble(line, (left - 2, top, canvas.wide - 18 - left, 13 * size), "left", BODY)
            top += 13 * size
        self._draw_storage(canvas, app, volume, left, (top + ground + 12) // 2 - 16, ground + 12)
        for place, row in enumerate(self.rows):
            self._draw_slot(canvas, app, row, place, ground + 128)

    @staticmethod
    def _draw_name(canvas: Canvas) -> None:
        x = 16 + canvas.pixels("mem", 16, 21, 3, TEXT) + 6
        wide = canvas.spelled("ROM", 3) + 12
        canvas.glow((x, 6, wide, 30), PINK, 70)
        canvas.panel((x, 6, wide, 30), (255, 190, 218), PINK, (255, 214, 232))
        canvas.pixels("ROM", x + 6, 21, 3, INK)
        canvas.pixels("ry", x + wide + 6, 21, 3, TEXT)

    def _draw_storage(self, canvas: Canvas, app: App, volume: Volume, x: int, y: int, bar: int) -> None:
        """How full the card is, from x and y, and what is on it, from the top of the bar."""
        library = app.data.library
        number, unit = size_text(volume.used).split(" ")
        x += canvas.pixels(number, x, y + 5, 6, TEXT) + 12
        x += canvas.pixels(unit, x, y + 16, 3, PINK) + 10
        canvas.text("used", x, y + 17, BODY, DIM)
        right = canvas.wide - 24
        canvas.text(f"{volume.percent}% full", right, y - 8, BODY, TEXT, True, right=True)
        canvas.text(f"{size_text(volume.free)} free", right, y + 14, BODY,
                    MINT if app.mood() == "roomy" else WARN, True, right=True)
        canvas.text(f"of {size_text(volume.total)}", right, y + 36, SMALL, DIM, right=True)

        usage = library.usage.get(library.root.dev, {})
        parts = [(c, CATEGORY_LABELS[c], usage.get(c, 0)) for c in CATEGORIES]
        rest = volume.used - sum(size for _, _, size in parts)
        if rest > volume.total * 0.01:
            parts.append(("unread", "Not scanned", rest))
        self._bar(canvas, parts, volume, bar)
        column = (canvas.wide - 40) // 4
        for i, (series, label, size) in enumerate(parts + [("", "Free", volume.free)]):
            left, y = 24 + (i % 4) * column, bar + 44 + (i // 4) * 36
            if series:
                canvas.fill((left, y - 7, 14, 14), series)
            else:
                canvas.box((left, y - 7, 14, 14), INK)
                canvas.box((left, y - 7, 14, 14), LINE, 2)
            canvas.text(label, left + 21, y, SMALL, DIM)
            canvas.text(size_text(size), left + 21, y + 17, SMALL, TEXT, True)

    @staticmethod
    def _bar(canvas: Canvas, parts: list[tuple[str, str, int]], volume: Volume, top: int) -> None:
        left, wide, tall = 20, canvas.wide - 40, 32
        canvas.panel((left, top, wide, tall), INK, INK, LAVENDER)
        # Compression can make files add up to more than the space they use.
        whole = max(volume.used + volume.free, sum(size for _, _, size in parts), 1)
        x, inner = float(left + 4), wide - 8
        for series, _, size in parts:
            share = inner * size / whole
            if share >= 1:
                span = max(2, round(x + share) - round(x) - 2)
                canvas.fill((round(x), top + 4, span, tall - 8), series)
                shine = canvas.surface.subsurface(canvas.spot((round(x), top + 4, span, 4)))
                shine.fill((60, 60, 60), special_flags=1)       # add light along the top
            x += share

    def _biggest(self, app: App) -> int:
        if self.biggest is None:
            self.biggest = next((file.size for file in app.data.library.largest(1)), 0)
        return self.biggest

    def _draw_slot(self, canvas: Canvas, app: App, row: str, place: int, top: int) -> None:
        issues = app.data.issues
        icon, label, value = {
            "systems": ("systems", "Systems", count_text(app.data.library.games, "game")),
            "largest": ("largest", "Largest files", f"Top: {size_text(self._biggest(app))}"),
            "ideas": ("ideas", "Suggestions", _ideas_text(app)),
            "health": ("health", "Health check", _health_text(app)),
            "volumes": ("cards", "Storage cards", count_text(len(app.data.storage.volumes), "volume")),
            "options": ("options", "Options", "Make it yours"),
        }[row]
        across, down = (canvas.wide - 22) // 3, (canvas.tall - FOOTER - 2 - top) // 2
        x, y = 14 + (place % 3) * across, top + (place // 3) * down
        rect = (x, y, across - 6, down - 6)
        chosen = place == self.cursor
        if chosen:
            highlight(canvas, rect)
        else:
            canvas.panel(rect)
        warn = row == "health" and issues and any(i.kind != COMPRESS for i in issues)
        if down >= 120:                         # room for a larger picture, with the words under it
            y += (down - 6 - 112) // 2
            canvas.icon(icon, x + 14, y, 4)
            x, y = x + 16, y + 60
        else:
            y += (down - 6 - 60) // 2           # in the middle of a box that is a little taller
            canvas.icon(icon, x + 10, y + 14)
            x += 52
        canvas.text(label, x, y + 20, BODY, TEXT, chosen)
        canvas.text(value, x, y + 41, SMALL, WARN if warn else DIM)


def _health_text(app: App) -> str:
    issues = app.data.issues
    if issues is None:
        return "Not finished" if app.data.done else "Checking\u2026"
    faults = sum(i.kind != COMPRESS for i in issues)
    return f"{faults} to review" if faults else "No problems"


def _ideas_text(app: App) -> str:
    if app.data.issues is None and not app.data.done:
        return "Thinking\u2026"
    space = memories.potential(app.ideas())
    return f"Up to {size_text(space)}" if space else "All good"


# Browsing ----------------------------------------------------------------------------------------

class Systems(ListScreen):
    title = "Systems"
    sorts = SORTS
    empty = ("No games yet", "Copy games into the folders inside roms, then press Y to rescan.")

    def __init__(self, systems: list[Folder]):
        self.largest = max((s.size for s in systems), default=0) or 1
        super().__init__(list(systems))

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        if not self.rows:
            return "no-games", {}
        return "systems", {"system": app.system_name(max(self.rows, key=lambda s: s.size).name)}

    def key(self, row: Folder, sort: str) -> Any:
        return {"size": -row.size, "files": -row.count, "name": 0}[sort], row.name.lower()

    def open(self, row: Folder, app: App) -> None:
        app.push(Browse(row, app.system_name(row.name)))

    def draw_row(self, canvas: Canvas, app: App, row: Folder, y: int, chosen: bool) -> None:
        info = app.data.systems.get(row.name)
        files = count_text(row.count, "file")
        detail = f"{count_text(row.games, 'game')}, {files}" if info and info.types else files
        self.item(canvas, y, chosen, icon_for(row), app.system_name(row.name), size_text(row.size),
                  detail, row.size / self.largest)


class Browse(ListScreen):
    sorts = SORTS
    empty = ("Nothing here", "This folder has no files in it.")

    def __init__(self, folder: Folder, title: str):
        self.title = title
        self.size = folder.size
        rows = [f for f in folder.folders if f.count] + folder.entries
        self.largest = max((r.size for r in rows), default=0) or 1
        super().__init__(rows)

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        share = self.size / (app.data.storage.volumes[0].used or 1)
        if share >= 0.1:
            return "browse-big", {"share": f"{share:.0%}"}
        return "browse-small" if self.size < 100_000_000 else "browse", {}

    def key(self, row: Folder | Entry, sort: str) -> Any:
        count = row.count if isinstance(row, Folder) else len(row.files)
        name = row.title if isinstance(row, Folder) else row.name
        return {"size": -row.size, "files": -count, "name": 0}[sort], name.lower()

    def open(self, row: Folder | Entry, app: App) -> None:
        app.push(Browse(row, row.title.rstrip("/")) if isinstance(row, Folder)
                 else Details.of_entry(row, app))

    def draw_row(self, canvas: Canvas, app: App, row: Folder | Entry, y: int, chosen: bool) -> None:
        if isinstance(row, Folder):
            kind = "Game" if row.launcher else "Game folder" if row.is_game else "Folder"
            detail = f"{kind}, {count_text(row.count, 'file')}"
        else:
            detail = extension(row.name).upper() or "File"
            if row.discs > 1:
                detail += f", {row.discs} discs"
            if len(row.files) > 1:
                detail += f", {count_text(len(row.files), 'file')}"
            if game := app.data.library.counted_in.get(row.files[0]):
                detail += f", game counted in {app.system_name(game.parent.name)}"
        name = row.title if isinstance(row, Folder) else row.name
        self.item(canvas, y, chosen, icon_for(row), name, size_text(row.size), detail,
                  row.size / self.largest)


class Largest(ListScreen):
    title = "Largest files"
    empty = ("No files yet", "Copy games to the card, then press Y to rescan.")
    select_label = "Details"

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        return "largest", {"size": size_text(self.rows[0].size) if self.rows else ""}

    def heading(self, app: App) -> tuple[str, str]:
        return self.title, f"top {len(self.rows)}" if self.rows else ""

    def open(self, row: File, app: App) -> None:
        app.push(Details.of_file(row, app))

    def draw_row(self, canvas: Canvas, app: App, row: File, y: int, chosen: bool) -> None:
        game = _game_of(row)
        where = f"for {game.title}" if game else f"in {app.relative(row.folder.path)}"
        self.item(canvas, y, chosen, icon_for(row), row.name, size_text(row.size),
                  f"{row.type.upper() or 'File'} {where}", row.size / (self.rows[0].size or 1))


# Health check --------------------------------------------------------------------------------------

class Health(ListScreen):
    title = "Health check"
    row_height = 66
    top = HEADER + 14
    ICONS = {EMPTY: "file", MISSING: "disc", PARTIAL: "save", COMPRESS: "compressed", "unreadable": "folder"}

    def __init__(self) -> None:
        super().__init__([EMPTY, MISSING, PARTIAL, COMPRESS, "unreadable"])

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        issues = app.data.issues
        if issues is None:
            return "checking", {}
        return "poorly" if any(i.kind != COMPRESS for i in issues) else "healthy", {}

    def heading(self, app: App) -> tuple[str, str]:
        if app.data.issues is None and not app.data.done:
            return self.title, f"checking {app.data.progress.label}"
        return self.title, ""

    def open(self, row: str, app: App) -> None:
        if row == "unreadable":
            if app.data.library.unreadable:
                app.push(Details("Could not be read", [
                    ("memROMry was refused access to these, so they are not in the totals.", DIM), ("", DIM),
                    *((f"{app.relative(path)}: {why}", TEXT)
                      for path, why in app.data.library.unreadable[:200])]))
        elif found := [i for i in app.data.issues or () if i.kind == row]:
            app.push(Issues(row, found))

    def draw_row(self, canvas: Canvas, app: App, row: str, y: int, chosen: bool) -> None:
        if row == "unreadable":
            count = len(app.data.library.unreadable)
            self.item(canvas, y, chosen, "folder", "Could not be read",
                      str(count) if count else "None", "Files or folders that refused access")
            return
        name, detail, _ = HEALTH[row]
        if app.data.issues is None:
            value = "Not finished" if app.data.done else "\u2026"
        else:
            found = [i for i in app.data.issues if i.kind == row]
            value = str(len(found)) if found else "None"
            if row == COMPRESS and found:
                value = f"about {size_text(sum(i.saving for i in found))}"
                detail = f"{count_text(len(found), 'game')} in uncompressed formats"
        self.item(canvas, y, chosen, self.ICONS[row], name, value, detail)


class Issues(ListScreen):
    select_label = "Details"

    def __init__(self, kind: str, issues: list[Issue]):
        self.title = HEALTH[kind][0]
        self.kind = kind
        super().__init__(issues)

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        return self.kind, {}

    def open(self, row: Issue, app: App) -> None:
        app.push(Details.of_issue(row, app))

    def draw_row(self, canvas: Canvas, app: App, row: Issue, y: int, chosen: bool) -> None:
        value = f"save {size_text(row.saving)}" if row.saving else size_text(row.size)
        detail = app.system_name(row.system)
        if row.saving:
            detail += f", now {size_text(row.size)}"
        elif len(row.notes) > 1:
            detail += f", {len(row.notes)} problems"
        self.item(canvas, y, chosen, Health.ICONS[row.kind], row.name, value, detail)


# Suggestions ---------------------------------------------------------------------------------------

class Ideas(ListScreen):
    title = "ROM's suggestions"
    row_height = 72

    def __init__(self) -> None:
        super().__init__(list(memories.KINDS))

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        if app.data.issues is None and not app.data.done:
            return "checking", {}
        return "ideas" if memories.potential(app.ideas()) else "no-ideas", {}

    def open(self, row: str, app: App) -> None:
        app.push(Suggestions(row, app))

    def draw_row(self, canvas: Canvas, app: App, row: str, y: int, chosen: bool) -> None:
        found = app.ideas()[row]
        title, about, _, _ = IDEAS[row]
        waiting = row == COMPRESSED and app.data.issues is None and not app.data.done
        space = sum(s.saving or s.game.size for s in found)
        value = "\u2026" if waiting else "None" if not found else size_text(space)
        if found and row == COMPRESSED:
            value = f"save {value}"
        self.item(canvas, y, chosen, "largest" if row == HEAVY else row, title, value, about,
                  under=count_text(len(found), "game") if found else "")


class Suggestions(ListScreen):
    """One kind of suggestion. X dismisses the one under the cursor."""

    def __init__(self, kind: str, app: App):
        self.kind = kind
        self.title = IDEAS[kind][0]
        self.empty = ("Nothing to show", IDEAS[kind][2])
        super().__init__(app.ideas()[kind])

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        return self.kind if self.rows else "no-ideas", {}

    def refresh(self, app: App) -> None:
        self.rows = app.ideas()[self.kind]
        self.move(0)

    def heading(self, app: App) -> tuple[str, str]:
        """Say how much is unknown, so that a short list is not mistaken for the whole story."""
        games = app.data.games
        if self.kind == FORGOTTEN:
            unknown = sum(not game.meta.last_played for game in games)
            return self.title, f"{unknown} with no history" if unknown else ""
        if self.kind == QUESTIONABLE:
            unknown = sum(game.meta.rating is None for game in games)
            return self.title, f"{unknown} unrated" if unknown else ""
        return self.title, ""

    def draw(self, canvas: Canvas, app: App) -> None:
        self.refresh(app)                       # something may have been protected since
        super().draw(canvas, app)

    def handle(self, action: str, app: App) -> None:
        if action == pad.SORT and self.rows and self.kind != PRECIOUS:
            dismiss(self.rows[self.cursor], app)
            self.refresh(app)                   # the next one moves up under the cursor
            self._situation = self.voice(app)[0]
            self.react(app, "dismissed")
        else:
            super().handle(action, app)

    def open(self, row: Suggestion, app: App) -> None:
        app.push(Advice(row, app))

    def hints(self) -> list[tuple[str, str]]:
        hints = super().hints()
        if self.rows and self.kind != PRECIOUS:
            hints.insert(2, ("X", "Dismiss"))
        return hints

    def draw_row(self, canvas: Canvas, app: App, row: Suggestion, y: int, chosen: bool) -> None:
        value = f"save {size_text(row.saving)}" if row.kind == COMPRESSED else size_text(row.game.size)
        game, system = row.game, app.system_name(row.game.system)
        icon = "largest" if row.kind == HEAVY else row.kind
        if row.kind == PRECIOUS:
            icon = ("shield" if game.key in app.prefs.protected
                    else "precious" if game.meta.favourite or game.played_often else "save")
        detail = f"{system}. {row.reasons[0]}"
        if row.kind == COMPRESSED:
            detail = f"{system}, now {size_text(game.size)}"
        elif canvas.width(detail, SMALL) > canvas.wide - 100:
            detail = row.reasons[0]
        self.item(canvas, y, chosen, icon, game.name, value, detail)


def dismiss(row: Suggestion, app: App) -> None:
    app.prefs.flip(app.prefs.dismissed, row.game.key, row.game.name)
    app.changed()


class Details(Screen):
    """Wrapped, scrollable text, so that long names can be read in full."""
    LINE_HEIGHT = 25

    def __init__(self, title: str, paragraphs: list[tuple[str, tuple]], key: str = "", name: str = ""):
        self.title = title
        self.paragraphs = paragraphs
        self.key, self.name = key, name         # the game this is about, if it can be protected
        self.lines: list[tuple[str, tuple]] = []
        self.first = 0

    def resize(self, wide: int, tall: int) -> None:
        if wide != self.wide:
            self.lines = []                     # to be wrapped again
        super().resize(wide, tall)

    @property
    def visible(self) -> int:
        return (self.tall - FOOTER - HEADER - 30) // self.LINE_HEIGHT

    def handle(self, action: str, app: App) -> None:
        step = {pad.UP: -1, pad.DOWN: 1, pad.PAGE_UP: -self.visible,
                pad.PAGE_DOWN: self.visible}.get(action)
        if step is not None:
            self.first = max(0, min(self.first + step, len(self.lines) - self.visible))
        elif action == pad.SELECT and self.key:
            kept = app.prefs.flip(app.prefs.protected, self.key, self.name)
            app.changed()
            self.react(app, "protected" if kept else "released")
        else:
            super().handle(action, app)

    def hints(self, app: App) -> list[tuple[str, str]]:
        if not self.key:
            return [("B", "Back")]
        return [("A", "Unprotect" if self.key in app.prefs.protected else "Protect"), ("B", "Back")]

    def draw(self, canvas: Canvas, app: App) -> None:
        if not self.lines:
            self.lines = [(line, colour) for text, colour in self.paragraphs
                          for line in canvas.wrap(text, canvas.wide - 2 * MARGIN - 16)]
        self.first = max(0, min(self.first, len(self.lines) - self.visible))
        canvas.header(self.title, "", *self.remark(app))
        canvas.panel((10, HEADER + 8, canvas.wide - 20, canvas.tall - HEADER - FOOTER - 16))
        hints, place = self.hints(app), ""
        if len(self.lines) > self.visible:
            hints.append(("L1 R1", "Page"))
            last = min(len(self.lines), self.first + self.visible)
            place = f"{self.first + 1}-{last} of {len(self.lines)}"
        canvas.footer(hints, place)
        if self.key in app.prefs.protected:
            canvas.icon("shield", canvas.wide - 54, HEADER + 16)
        for i, (line, colour) in enumerate(self.lines[self.first:self.first + self.visible]):
            y = HEADER + 28 + i * self.LINE_HEIGHT
            if colour == LAVENDER:
                canvas.heading(line, MARGIN + 8, y, canvas.wide - 2 * MARGIN, colour)
            else:
                canvas.text(line, MARGIN + 8, y, BODY, colour, colour == PINK)

    @classmethod
    def of_file(cls, file: File, app: App) -> Details:
        game = _game_of(file)
        owner = memories.owner(file, app.data.games, app.data.library)
        about = (owner.key, owner.name) if owner else ()
        part = [(f"Part of: {game.title} ({app.system_name(game.parent.name)})", TEXT)] if game else []
        if home := app.data.library.counted_in.get(file):
            part = [(f"This starts a game that is counted in {app.system_name(home.parent.name)}.", TEXT)]
        return cls("File", [(file.name, MINT), ("", DIM), *_sizes(file, app), *part,
                            (f"Type: {file.type.upper() or 'none'}", TEXT),
                            (f"Kept as: {CATEGORY_LABELS[file.category]}", TEXT),
                            (f"Folder: {app.relative(file.folder.path)}", TEXT)], *about)

    @classmethod
    def of_entry(cls, entry: Entry, app: App) -> Details:
        if len(entry.files) == 1 and not entry.problems:
            return cls.of_file(entry.files[0], app)
        owner = memories.owner(entry.files[0], app.data.games, app.data.library)
        text = [(entry.name, MINT), ("", DIM), *_sizes(entry, app),
                (f"Folder: {app.relative(entry.folder.path)}", TEXT)]
        if entry.discs:
            text.append((f"Discs: {entry.discs}, matched by {entry.via}", TEXT))
        text += [(problem, WARN) for _, problem in entry.problems]
        text += [("", DIM), (count_text(len(entry.files), "file"), MINT)]
        text += [(f"{size_text(f.size)}  {f.name}", TEXT) for f in entry.files]
        return cls("Game" if entry.game else "Files", text, *((owner.key, owner.name) if owner else ()))

    @classmethod
    def of_issue(cls, issue: Issue, app: App) -> Details:
        title, _, advice = HEALTH[issue.kind]
        text = [(issue.name, MINT), ("", DIM), *((note, TEXT) for note in issue.notes)]
        if issue.saving:
            text.append((f"Now {size_text(issue.size)}. Compressed, about "
                         f"{size_text(issue.size - issue.saving)}.", TEXT))
        text += [("", DIM), (f"Where: {app.relative(issue.path)}", DIM), ("", DIM), (advice, TEXT),
                 ("", DIM), ("memROMry has not changed anything.", DIM)]
        return cls(title, text)


class Advice(Details):
    """One suggestion in full: the game, the space, why, and what to think about first."""

    def __init__(self, row: Suggestion, app: App):
        self.row = row
        game = row.game
        space = [(f"Space used: {size_text(game.size)}", TEXT)]
        if row.kind == COMPRESSED:
            space.append((f"Could save: about {size_text(row.saving)}", MINT))
        elif row.kind != PRECIOUS:
            space.append((f"Would free: {size_text(row.saving)}", MINT))
        text = [(game.name, PINK), (app.system_name(game.system), DIM), *space, ("", DIM),
                ("Why it is here", LAVENDER), *((reason, TEXT) for reason in row.reasons), ("", DIM),
                ("Worth knowing", LAVENDER), *((note, TEXT) for note in row.notes)]
        if row.kind != PRECIOUS:
            text += [("", DIM), ("If you agree", LAVENDER), (IDEAS[row.kind][3], TEXT)]
        text += [("", DIM), (f"Where: {app.relative(game.path)}", DIM)]
        super().__init__(IDEAS[row.kind][0], text, game.key, game.name)

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        return self.row.kind, {}

    def hints(self, app: App) -> list[tuple[str, str]]:
        hints = super().hints(app)
        if self.row.kind != PRECIOUS:
            again = self.key in app.prefs.dismissed
            hints.append(("X", "Bring back" if again else "Dismiss"))
        return hints

    def handle(self, action: str, app: App) -> None:
        if action == pad.SORT and self.row.kind != PRECIOUS:
            dismiss(self.row, app)
            self.react(app, "dismissed" if self.key in app.prefs.dismissed else "restored")
        else:
            super().handle(action, app)


def _game_of(file: File) -> Folder | None:
    """The port this file belongs to, if a launcher led to it."""
    folder = file.folder
    while folder and not folder.launcher:
        folder = folder.parent
    return folder


def _sizes(item: File | Entry, app: App) -> list[tuple[str, tuple]]:
    label = "Space used (estimated)" if app.data.library.estimated else "Space used"
    return [(f"{label}: {size_text(item.size)}", TEXT), (f"File size: {size_text(item.logical)}", TEXT)]


# Cards and options -----------------------------------------------------------------------------------

class Volumes(ListScreen):
    title = "Storage cards"
    row_height = 96
    top = HEADER + 10
    roles = {"games": "In use for games and saves", "library": "Part of your game library",
             "system": "Firmware", "idle": "Not in use"}

    def __init__(self, volumes: list[Volume]):
        self.can_open = {v.mount for v in volumes[1:]
                         if v.role == "games" or os.path.isdir(os.path.join(v.mount, "roms"))}
        super().__init__(list(volumes))

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        return "volumes", {}

    def hints(self) -> list[tuple[str, str]]:
        hints = super().hints()
        return hints if self.rows[self.cursor].mount in self.can_open else hints[1:]

    def open(self, row: Volume, app: App) -> None:
        if row.mount in self.can_open:
            app.look_at(app.platform.root if row.role == "games" else row.mount)

    def draw_row(self, canvas: Canvas, app: App, row: Volume, y: int, chosen: bool) -> None:
        canvas.panel((20, y + 24, 40, 40), INK, (38, 27, 70), PINK if chosen else LINE)
        canvas.icon("cards", 24, y + 28)
        x, right = 70, canvas.wide - 26
        value = "Unavailable" if row.error else f"{row.percent}% full"
        used = canvas.text(value, right, y + 17, BODY, TEXT, True, right=True)
        canvas.text(canvas.fit(f"{row.card}: {self.roles[row.role]}", right - used - 16 - x, BODY, chosen),
                    x, y + 17, BODY, TEXT, chosen)
        canvas.text(canvas.fit(f"{row.mount}  {row.filesystem}".strip(), right - x, SMALL), x, y + 38,
                    SMALL, DIM)
        if row.error:
            canvas.text(row.error, x, y + 66, SMALL, WARN)
            return
        canvas.meter(x, y + 53, right - x, 10, row.percent / 100, chosen)
        canvas.text(f"{size_text(row.used)} used, {size_text(row.free)} free, "
                    f"{size_text(row.total)} in total", x, y + 77, SMALL, DIM)


class Options(ListScreen):
    title = "Options"
    row_height = 66
    top = HEADER + 14
    select_label = "Change"

    def __init__(self) -> None:
        super().__init__(["motion", "comments", "protected", "dismissed", "about"])

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        return "options", {}

    def hints(self) -> list[tuple[str, str]]:
        self.select_label = "Change" if self.cursor < 2 else "Open"
        return super().hints()

    def open(self, row: str, app: App) -> None:
        prefs = app.prefs
        if row == "motion":
            prefs.calm = not prefs.calm
        elif row == "comments":
            prefs.chatty = not prefs.chatty
        elif row == "about":
            app.push(Details("About memROMry", [
                ("memROMry: more room for ROMs.", MINT), (f"Version {__version__}, by {__author__}", TEXT),
                (HOME_PAGE.removeprefix("https://"), TEXT), ("", DIM),
                ("ROM looks after your memories. He reads everything, changes nothing, and never "
                 "goes online.", TEXT), ("", DIM),
                ("The one thing memROMry saves is a small settings file, for the choices you make "
                 "here and the games you protect or dismiss.", TEXT), ("", DIM),
                (app.platform.settings or "On this computer, choices are not saved.", DIM), ("", DIM),
                ("Copyright 2026 Benjamin Gorman and memROMry contributors. This is free software "
                 "with no warranty. You may share it and change it under the GNU General Public "
                 "License, version 3. If you do, keep this credit and share your source code.", DIM)]))
            return
        else:
            app.push(Kept(row, app))
            return
        prefs.save()
        app.changed()

    def draw_row(self, canvas: Canvas, app: App, row: str, y: int, chosen: bool) -> None:
        prefs = app.prefs
        icon, name, value, detail = {
            "motion": ("ideas", "Animation", "Reduced" if prefs.calm else "Full",
                       "Reduced keeps ROM still"),
            "comments": ("file", "ROM's comments", "On" if prefs.chatty else "Off",
                         "He won't be offended. Probably"),
            "protected": ("shield", "Protected games", str(len(prefs.protected) or "None"),
                          "Never suggested for anything"),
            "dismissed": ("forgotten", "Dismissed suggestions", str(len(prefs.dismissed) or "None"),
                          "Hidden until you bring them back"),
            "about": ("precious", "About memROMry", __version__, "More room for ROMs"),
        }[row]
        if not prefs.saved and row in ("motion", "protected"):
            detail = "Could not be saved: lasts until you exit"
        self.item(canvas, y, chosen, icon, name, value, detail)


class Kept(ListScreen):
    """The games on one of the lists that memROMry remembers. A takes one off."""

    def __init__(self, which: str, app: App):
        self.which = which
        self.title = "Protected games" if which == "protected" else "Dismissed suggestions"
        self.select_label = "Unprotect" if which == "protected" else "Bring back"
        self.empty = ("Nothing here", "Open a game or a suggestion and press A to protect it."
                      if which == "protected" else "Press X on a suggestion to hide it for good.")
        super().__init__(self._rows(app))

    def _rows(self, app: App) -> list[tuple[str, str]]:
        return sorted(getattr(app.prefs, self.which).items(), key=lambda row: row[1].lower())

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        return "options", {}

    def open(self, row: tuple[str, str], app: App) -> None:
        app.prefs.flip(getattr(app.prefs, self.which), *row)
        app.changed()
        self.rows = self._rows(app)
        self.move(0)
        self.react(app, "released" if self.which == "protected" else "restored")

    def draw_row(self, canvas: Canvas, app: App, row: tuple[str, str], y: int, chosen: bool) -> None:
        icon = "shield" if self.which == "protected" else "forgotten"
        self.item(canvas, y, chosen, icon, row[1], "", row[0])
