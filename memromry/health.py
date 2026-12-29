# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""Checks that only report what the files themselves prove. Nothing is ever changed.

Each header check reads a few bytes and compares the size a format records about
itself with the size of the file. A format without such a record is not judged.
"""

from __future__ import annotations

import os
import re
import struct
import zlib
from dataclasses import dataclass, field

from .games import MISSING, PARTIAL
from .library import Entry, File, Folder, Library, Progress, extension
from .platforms import GAMES
from .systems import System

EMPTY, COMPRESS = "empty", "compress"
KINDS = (EMPTY, MISSING, PARTIAL, COMPRESS)

# Files that only exist to give the frontend something to launch; empty is normal.
# KNULLI ships several of these with zero bytes.
MARKERS = {"scummvm", "libretro", "odc", "sdlpop", "vxt", "cannonball", "easyrpg", "cdogs",
           "cgenius", "tyrian", "devilutionx", "eduke32", "moonlight", "solarus", "game"}
UNFINISHED = {"part", "partial", "crdownload", "filepart", "download", "opdownload",
              "aria2", "!qb", "!ut"}
RSYNC_TEMP = re.compile(r"^\.(.+)\.[A-Za-z0-9]{6}$")
SYNCTHING_TEMP = re.compile(r"^\.syncthing\..+\.tmp$")       # KNULLI has Syncthing built in

CONVERTIBLE = {"cue", "gdi", "toc", "iso"}   # what the usual tool, chdman, accepts
RAW_IMAGES = {"bin", "img", "iso", "raw"}
SAMPLES, SAMPLE_SIZE = 8, 64 * 1024
WORTH_COMPRESSING = 16 * 1024 * 1024        # ignore images smaller than this
WORTH_REPORTING = 0.10                      # and savings below 10%


@dataclass
class Issue:
    kind: str
    system: str                 # folder name, e.g. "psx"
    name: str
    path: str
    size: int
    notes: list[str] = field(default_factory=list)
    saving: int = 0


def check(library: Library, systems: dict[str, System],
          progress: Progress | None = None) -> list[Issue]:
    progress = progress or Progress()
    issues: list[Issue] = []
    for folder in library.systems:
        progress.label = folder.name
        types = systems[folder.name].types if folder.name in systems else frozenset()
        for sub in folder.walk():
            for entry in sub.entries:
                progress.check()
                issues += _check_entry(entry, folder, types)
    issues.sort(key=lambda i: (KINDS.index(i.kind), -i.saving, i.system, i.name.lower()))
    return issues


def _check_entry(entry: Entry, system: Folder, types: frozenset[str]) -> list[Issue]:
    def issue(kind: str, notes: list[str], file: File | None = None, saving: int = 0) -> Issue:
        source = file or entry
        path = file.path if file else os.path.join(entry.folder.path, entry.files[0].name)
        return Issue(kind, system.name, source.name, path, source.size, notes, saving)

    found = []
    for file in entry.files:
        if file.category != GAMES:
            continue
        if _is_unfinished(file.name, types):
            found.append(issue(PARTIAL, ["The name shows an interrupted copy or download."], file))
        elif not entry.game:
            continue
        elif not file.logical:
            if file.type not in MARKERS:
                found.append(issue(EMPTY, ["This file has no data in it."], file))
        elif note := truncated(file.path, file.logical):
            found.append(issue(PARTIAL, [note], file))
    for kind in (MISSING, PARTIAL):
        notes = [text for problem, text in entry.problems if problem == kind]
        if notes:
            found.append(issue(kind, notes))
    if entry.game and not found and (target := _target(types)):
        saving = _saving(entry)
        if saving:
            found.append(issue(COMPRESS, [f"This system can also play {target} files."],
                               saving=saving))
    return found


def _is_unfinished(name: str, types: frozenset[str]) -> bool:
    if extension(name) in UNFINISHED or SYNCTHING_TEMP.match(name):
        return True
    temp = RSYNC_TEMP.match(name)
    return bool(temp and extension(temp[1]) in types)


def truncated(path: str, size: int) -> str:
    """Why this file must be cut short, or "" if there is no proof that it is."""
    test = {"zip": _zip, "7z": _7z, "chd": _chd, "iso": _iso, "cso": _cso}.get(extension(path))
    if not test:
        return ""
    try:
        with open(path, "rb") as handle:
            return test(handle, size)
    except (OSError, struct.error):
        return ""


def _zip(handle, size: int) -> str:
    # The index is the last thing written. Nearly every archive ends with exactly 22 bytes of it.
    for tail in (22, 22 + 65535):
        handle.seek(max(0, size - tail))
        data = handle.read(tail)
        found = data.rfind(b"PK\x05\x06")
        if found >= 0 and len(data) - found >= 22:
            return ""
    handle.seek(0)
    if handle.read(2) != b"PK":
        return ""                                    # not a zip at all, so no evidence
    return "The zip index at the end of the file is missing."


def _7z(handle, size: int) -> str:
    head = handle.read(32)
    if head[:6] != b"7z\xbc\xaf\x27\x1c":
        return ""
    offset, length = struct.unpack_from("<QQ", head, 12)
    return _shorter(32 + offset + length, size)


def _chd(handle, size: int) -> str:
    head = handle.read(124)
    if head[:8] != b"MComprHD" or struct.unpack_from(">I", head, 12)[0] != 5:
        return ""
    map_offset, meta_offset = struct.unpack_from(">QQ", head, 40)
    if max(map_offset, meta_offset) >= size:
        return "The CHD header points past the end of the file."
    return ""


def _iso(handle, size: int) -> str:
    handle.seek(16 * 2048)
    head = handle.read(132)
    if head[1:6] != b"CD001":
        return ""
    expected = struct.unpack_from("<I", head, 80)[0] * struct.unpack_from("<H", head, 128)[0]
    # Some dumping tools leave off a little trailing padding; that is harmless.
    return _shorter(expected, size, slack=max(1024 * 1024, expected // 100))


def _cso(handle, size: int) -> str:
    head = handle.read(24)
    if head[:4] != b"CISO":
        return ""
    total, block = struct.unpack_from("<QI", head, 8)
    if not block:
        return ""
    handle.seek(24 + 4 * (total // block))
    last = struct.unpack("<I", handle.read(4))[0]
    return _shorter((last & 0x7FFFFFFF) << head[21], size)


def _shorter(expected: int, size: int, slack: int = 0) -> str:
    if size + slack >= expected:
        return ""
    return f"The file is {100 * size // expected}% of the size its header says it should be."


def _target(types: frozenset[str]) -> str:
    """The compressed disc format this system's emulators accept, if any."""
    return "CHD" if "chd" in types else "CSO" if "cso" in types else ""


def _saving(entry: Entry) -> int:
    if not any(f.type in CONVERTIBLE for f in entry.files):
        return 0
    images = [f for f in entry.files if f.type in RAW_IMAGES and f.logical >= WORTH_COMPRESSING]
    saving = sum(int(f.size * (1 - _ratio(f))) for f in images)
    return saving if saving > entry.size * WORTH_REPORTING else 0


def sample_offsets(size: int) -> list[int]:
    return [(size - SAMPLE_SIZE) * i // (SAMPLES - 1) for i in range(SAMPLES)]


def _ratio(file: File) -> float:
    """Compress small samples from across the image. 0.6 means it shrinks to 60%."""
    before = after = 0
    try:
        with open(file.path, "rb") as handle:
            for offset in sample_offsets(file.logical):
                handle.seek(offset)
                data = handle.read(SAMPLE_SIZE)
                before += len(data)
                after += len(zlib.compress(data, 1))
    except OSError:
        return 1.0
    return min(1.0, after / before) if before else 1.0
