# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""Read a user-data folder into a tree. This module never writes and never follows links."""

from __future__ import annotations

import heapq
import os
import re
import stat
from collections import Counter
from collections.abc import Iterator

from .platforms import ART, CATEGORIES, GAMES, OTHER, SAVES, Platform
from .systems import System

MEDIA_FOLDERS = {"images", "videos", "manuals", "media", "medias", "artwork"}
MEDIA_TYPES = {"png", "jpg", "jpeg", "gif", "webp", "mp4", "mkv", "avi", "webm", "pdf"}
SAVE_FILE = re.compile(r"\.(srm|sav|rtc|eep|fla|mpk|mcr|mcd|state(\d+|\.auto)?(\.png)?)$", re.I)
HOUSEKEEPING = {"_info.txt", ".keep", ".ds_store", "thumbs.db", "desktop.ini"}

# What a folder is, which decides how the files inside it are classified.
ROMS, SYSTEM, INSIDE = "roms", "system", "inside"


class Cancelled(Exception):
    pass


class File:
    __slots__ = ("name", "folder", "logical", "size", "category")

    def __init__(self, name: str, folder: Folder, logical: int, size: int, category: str):
        self.name = name
        self.folder = folder
        self.logical = logical      # how long the file is
        self.size = size            # how much of the card it takes up
        self.category = category

    @property
    def path(self) -> str:
        return os.path.join(self.folder.path, self.name)

    @property
    def type(self) -> str:
        return extension(self.name)


class Entry:
    """One line in a file list: a single file, or several that make up one game."""
    __slots__ = ("name", "folder", "files", "size", "logical", "game", "discs", "via", "problems")

    def __init__(self, name: str, folder: Folder, files: list[File], game: bool = False):
        self.name = name
        self.folder = folder
        self.files = files
        self.size = sum(f.size for f in files)
        self.logical = sum(f.logical for f in files)
        self.game = game
        self.discs = 0
        self.via = ""               # how the discs were matched: "playlist" or "file names"
        self.problems: list[tuple[str, str]] = []   # (kind, explanation)

    def absorb(self, other: Entry) -> None:
        self.files += other.files
        self.size += other.size
        self.logical += other.logical
        self.problems += other.problems
        self.game |= other.game


class Folder:
    __slots__ = ("name", "path", "parent", "zone", "dev", "folders", "files", "entries",
                 "size", "logical", "count", "games", "is_game", "launcher")

    def __init__(self, name: str, path: str, parent: Folder | None, zone: str, dev: int):
        self.name = name
        self.path = path
        self.parent = parent
        self.zone = zone
        self.dev = dev
        self.folders: list[Folder] = []
        self.files: list[File] = []
        self.entries: list[Entry] = []
        self.size = self.logical = self.count = self.games = 0
        self.is_game = False        # e.g. "doom.pc/": the whole folder is one game
        self.launcher: File | None = None   # the script that starts the game kept in this folder

    @property
    def title(self) -> str:
        return os.path.splitext(self.launcher.name)[0] if self.launcher else self.name + "/"

    def walk(self) -> Iterator[Folder]:
        """This folder and everything below it, parents before children."""
        stack = [self]
        while stack:
            folder = stack.pop()
            yield folder
            stack.extend(folder.folders)


class Library:
    def __init__(self, root: Folder, roms: str):
        self.root = root
        self.roms_path = roms
        self.systems: list[Folder] = []
        self.empty_systems = 0
        self.usage: dict[int, Counter] = {}     # device -> category -> bytes on disk
        self.unreadable: list[tuple[str, str]] = []
        self.links = 0
        self.counted_in: dict[File, Folder] = {}    # launcher -> game folder counted elsewhere
        self.estimated = False      # True if disk use had to be worked out from file sizes

    def total(self, category: str) -> int:
        return sum(usage[category] for usage in self.usage.values())

    @property
    def games(self) -> int:
        return sum(s.games for s in self.systems)

    def largest(self, count: int = 100) -> list[File]:
        files = (f for folder in self.root.walk() for f in folder.files)
        return heapq.nlargest(count, files, key=lambda f: (f.size, f.name))


def on_this_card(path: str, library: Library, platform: Platform) -> str:
    """Files name the usual place, but the card being read may be mounted somewhere else."""
    if path.startswith(library.root.path + "/") or not path.startswith(platform.root + "/"):
        return path
    return library.root.path + path[len(platform.root):]


class Progress:
    """Written by the worker thread and read by the interface."""
    def __init__(self) -> None:
        self.label = ""
        self.files = 0
        self.bytes = 0
        self.cancelled = False

    def check(self) -> None:
        if self.cancelled:
            raise Cancelled


def extension(name: str) -> str:
    return os.path.splitext(name)[1][1:].lower()


def is_media_folder(name: str) -> bool:
    name = name.lower()
    return name in MEDIA_FOLDERS or name.startswith("downloaded_")


def scan(platform: Platform, systems: dict[str, System], root: str | None = None,
         skip: set[str] = frozenset(), clusters: dict[int, int] | None = None,
         progress: Progress | None = None) -> Library:
    """Read every file under root. Raises OSError only if root itself cannot be read."""
    root = (root or platform.root).rstrip("/") or "/"
    progress = progress or Progress()
    clusters = clusters or {}
    base = os.stat(root)
    if not stat.S_ISDIR(base.st_mode):
        raise NotADirectoryError(20, "Not a folder", root)
    allowed = {base.st_dev, *clusters}
    top = Folder("", root, None, OTHER, base.st_dev)
    library = Library(top, os.path.join(root, platform.roms))
    hard_links: set[tuple[int, int]] = set()
    overhead: Counter = Counter()       # space taken by the folders themselves
    seen_blocks: set[int] = set()

    stack = [top]
    while stack:
        progress.check()
        folder = stack.pop()
        if folder.parent is top or (folder.parent and folder.parent.zone == ROMS):
            progress.label = folder.name
        try:
            with os.scandir(folder.path) as found:
                for item in found:
                    try:
                        if item.is_symlink():
                            library.links += 1
                            continue
                        info = item.stat(follow_symlinks=False)
                        if stat.S_ISDIR(info.st_mode):
                            if item.path in skip or info.st_dev not in allowed:
                                continue
                            overhead[info.st_dev] += _blocks(info)
                            child = Folder(item.name, item.path, folder, OTHER, info.st_dev)
                            child.zone = _zone(child, platform, top)
                            folder.folders.append(child)
                        elif stat.S_ISREG(info.st_mode):
                            size = _blocks(info)
                            if size and info.st_size:
                                seen_blocks.add(folder.dev)
                            if info.st_nlink > 1:
                                key = (info.st_dev, info.st_ino)
                                if key in hard_links:
                                    size = 0
                                hard_links.add(key)
                            folder.files.append(File(item.name, folder, info.st_size, size,
                                                     _category(item.name, folder, systems)))
                            progress.files += 1
                            progress.bytes += (platform.trust_blocks and size) or info.st_size
                            if not progress.files % 256:
                                progress.check()
                    except OSError as error:
                        library.unreadable.append((item.path, error.strerror or "Unreadable"))
        except OSError as error:
            if folder is top:
                raise
            library.unreadable.append((folder.path, error.strerror or "Unreadable"))
        stack.extend(folder.folders)

    _finish(library, platform, clusters, seen_blocks, overhead)
    return library


def _blocks(info: os.stat_result) -> int:
    return getattr(info, "st_blocks", 0) * 512


def _zone(folder: Folder, platform: Platform, top: Folder) -> str:
    parent = folder.parent
    relative = "" if parent.zone in (SYSTEM, INSIDE, ROMS) \
        else folder.path[len(top.path):].strip("/")
    if relative == platform.roms:
        return ROMS
    if relative in platform.folders:
        return platform.folders[relative]
    if parent.zone == ROMS:
        return SYSTEM
    if parent.zone == SYSTEM:
        return ART if is_media_folder(folder.name) else INSIDE
    return parent.zone


def _category(name: str, folder: Folder, systems: dict[str, System]) -> str:
    zone = folder.zone
    if zone in CATEGORIES:
        return zone
    lower = name.lower()
    if zone == ROMS or lower in HOUSEKEEPING or lower.startswith(("._", "gamelist.xml")):
        return OTHER
    if SAVE_FILE.search(lower):
        return SAVES
    if zone == SYSTEM and extension(lower) in MEDIA_TYPES:
        system = systems.get(folder.name)
        if not system or extension(lower) not in system.types:
            return ART
    return GAMES


def recategorise(library: Library, folder: Folder, home: Folder, systems: dict[str, System]) -> None:
    """Treat a folder as part of a game in home, wherever on the card it is."""
    for sub in folder.walk():
        sub.zone = INSIDE
        for file in sub.files:
            category = _category(file.name, sub, systems)
            library.usage[sub.dev][file.category] -= file.size
            library.usage[sub.dev][category] += file.size
            file.category = category


def _finish(library: Library, platform: Platform, clusters: dict[int, int],
            seen_blocks: set[int], overhead: Counter) -> None:
    folders = list(library.root.walk())
    for folder in folders:
        if platform.trust_blocks and folder.dev in seen_blocks:
            continue
        # This filesystem does not report disk use, so round up to whole clusters.
        unit = clusters.get(folder.dev, 4096)
        for file in folder.files:
            file.size = -(-file.logical // unit) * unit
            library.estimated |= file.size > 0
    for folder in reversed(folders):
        usage = library.usage.setdefault(folder.dev, Counter())
        for file in folder.files:
            usage[file.category] += file.size
        folder.size = sum(f.size for f in folder.files) + sum(f.size for f in folder.folders)
        folder.logical = (sum(f.logical for f in folder.files)
                          + sum(f.logical for f in folder.folders))
        folder.count = len(folder.files) + sum(f.count for f in folder.folders)
    for dev, size in overhead.items():
        library.usage.setdefault(dev, Counter())[OTHER] += size
    for folder in library.root.folders:
        if folder.zone != ROMS:
            continue
        for system in folder.folders:
            if any(f.name.lower() not in HOUSEKEEPING and not f.name.startswith("gamelist.xml")
                   for sub in system.walk() for f in sub.files):
                library.systems.append(system)
            else:
                library.empty_systems += 1
