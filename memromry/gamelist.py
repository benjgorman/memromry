# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""What the frontend has recorded about each game: ratings, favourites and play history.

EmulationStation leaves out anything that still has its default value, so a game without a
play count may be unplayed, or may have been played before the card was moved or the list was
rebuilt. Everything missing is therefore None, meaning unknown.
"""

from __future__ import annotations

import os
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime

from .library import File, Folder, Library, on_this_card
from .platforms import Platform


@dataclass(frozen=True)
class Meta:
    name: str = ""
    rating: float | None = None             # 0 to 1
    plays: int | None = None
    last_played: datetime | None = None
    seconds: int | None = None              # time played in total
    favourite: bool = False

    def __or__(self, other: Meta) -> Meta:
        """Two entries for one game: its discs, or the same port listed in two sections."""
        def both(a, b, combine):
            return combine(a, b) if a is not None and b is not None else b if a is None else a
        return Meta(self.name or other.name,
                    self.rating if self.rating is not None else other.rating,
                    both(self.plays, other.plays, int.__add__),
                    both(self.last_played, other.last_played, max),
                    both(self.seconds, other.seconds, int.__add__),
                    self.favourite or other.favourite)


UNKNOWN = Meta()


def read(library: Library, platform: Platform) -> dict[str, Meta]:
    """Details by lower-case path, for every game any of the card's lists mentions."""
    found: dict[str, Meta] = {}
    recent = _folder(library, platform.recovery)
    for system in library.systems:
        listing = next((f for f in system.files if f.name.lower() == "gamelist.xml"), None)
        if listing:
            _parse(listing, system, library, platform, found)
        # Changes the frontend has not merged into the list yet. Each names the size of the
        # list it belongs to; if that no longer matches, EmulationStation ignores it too.
        version = str(listing.logical if listing else 0)
        for sub in recent.folders if recent else ():
            if sub.name == system.name:
                for folder in sub.walk():
                    for file in folder.files:
                        if file.type == "xml":
                            _parse(file, system, library, platform, found, version)
    return found


def _folder(library: Library, relative: str) -> Folder | None:
    folder = library.root
    for name in filter(None, relative.split("/")):
        folder = next((f for f in folder.folders if f.name == name), None)
        if not folder:
            return None
    return folder if relative else None


def _parse(file: File, system: Folder, library: Library, platform: Platform,
           found: dict[str, Meta], version: str = "") -> None:
    try:
        with open(file.path, "rb") as handle:
            for event, node in ET.iterparse(handle, ("start", "end")):
                if event == "start":
                    if node.tag == "gameList" and version and node.get("parentHash") != version:
                        return
                elif node.tag in ("game", "folder"):
                    path = on_this_card((node.findtext("path") or "").strip(), library, platform)
                    if path:
                        path = os.path.normpath(os.path.join(system.path, path)).lower()
                        found[path] = _meta(node, platform)
                    node.clear()                    # a big list would otherwise fill memory
    except (OSError, ET.ParseError, ValueError):
        pass                                        # damaged from here on: keep what was read


def _meta(node: ET.Element, platform: Platform) -> Meta:
    def number(tag: str, kind: type) -> float | int | None:
        try:
            value = kind((node.findtext(tag) or "").strip())
        except ValueError:
            return None
        return value if value > 0 else None         # 0 and -1 both mean "not known"

    rating = number("rating", float)
    try:
        played = datetime.strptime((node.findtext("lastplayed") or "").strip()[:15], "%Y%m%dT%H%M%S")
    except ValueError:
        played = None
    if played and played.year < platform.since:
        played = None                               # the clock was wrong
    return Meta((node.findtext("name") or "").strip(),
                rating if rating is not None and rating <= 1 else None,
                number("playcount", int), played, number("gametime", int),
                (node.findtext("favorite") or "").strip().lower() == "true")
