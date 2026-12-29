# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""Turn the files of one system into games: discs, tracks and playlists belong together."""

from __future__ import annotations

import os
import re

from .library import SYSTEM, Entry, File, Folder, extension, is_media_folder
from .platforms import GAMES
from .systems import System

MISSING, PARTIAL = "missing", "partial"

SHEETS = ("cue", "gdi", "ccd", "mds", "toc")
COMPANIONS = {"cue": {"sbi", "sub"}, "ccd": {"img", "sub"}, "mds": {"mdf"}, "gdi": set(), "toc": set()}
DISC_TYPES = {*SHEETS, "chd", "iso", "cso", "pbp", "cdi", "rvz", "wbfs", "m3u", "mdf"}
TOP_LEVEL_ONLY = {"ports", "tools"}        # game data sits beside the launch scripts
SHEET_LIMIT = 256 * 1024                   # a real sheet is tiny; never read a mislabelled image

DISC = re.compile(r"\s*[(\[](?:disc|disk|cd|side)\s*([0-9]+|[a-h])(?:\s*of\s*\d+)?[)\]]", re.I)
CUE_LINE = re.compile(r'^\s*(?:FILE\s+(?:"([^"]+)"|(\S+))|TRACK\s+\d+\s+(\S+))', re.I | re.M)
GDI_LINE = re.compile(r'^\s*\d+\s+\d+\s+\d+\s+\d+\s+(?:"([^"]+)"|(\S+))\s+\S+\s*$', re.M)


def group(folder: Folder, system: System | None) -> None:
    """Fill in entries and game counts for one system folder."""
    types = system.types if system else frozenset()
    folders = list(folder.walk())
    listed = _folders_with_games(folder, types)

    owner: dict[File, Entry] = {}
    for sub in folders:
        for file in sub.files:
            game = (sub in listed and file.category == GAMES and file.type in types
                    and not file.name.startswith("."))
            owner[file] = Entry(file.name, sub, [file], game)
    for sub in folders:
        if sub.launcher:
            owner[sub.launcher].folder = sub       # list the script with the game it starts

    sheets = [f for f in owner if f.category == GAMES and f.type in SHEETS]
    playlists = [f for f in owner if f.category == GAMES and f.type == "m3u"]
    if sheets or playlists:
        index = {os.path.normcase(f.path).lower(): f for f in owner}
        for sheet in sheets:
            _join_sheet(sheet, owner, index)
        for playlist in playlists:
            _join_playlist(playlist, owner, index)
    _join_discs(owner)

    for sub in folders:
        sub.entries = []
    for entry in dict.fromkeys(owner.values()):
        entry.folder.entries.append(entry)
    for sub in reversed(folders):
        sub.size = sum(e.size for e in sub.entries) + sum(f.size for f in sub.folders)
        sub.logical = sum(e.logical for e in sub.entries) + sum(f.logical for f in sub.folders)
        sub.count = (sum(len(e.files) for e in sub.entries) + sum(f.count for f in sub.folders))
        sub.games = 1 if sub.is_game else (sum(e.game for e in sub.entries)
                                           + sum(f.games for f in sub.folders))


def _folders_with_games(top: Folder, types: frozenset[str]) -> set[Folder]:
    """The folders the frontend looks in. Same rules as KNULLI's EmulationStation."""
    listed, stack = {top}, [top]
    while stack:
        for sub in stack.pop().folders:
            name = sub.name.lower()
            if sub.launcher or extension(name) in types:
                sub.is_game = True
            elif not (top.name in TOP_LEVEL_ONLY or name.startswith(".") or name == "assets"
                      or is_media_folder(name)):
                listed.add(sub)
                stack.append(sub)
    return listed


def read_text(file: File) -> str:
    try:
        with open(file.path, "rb") as handle:
            data = handle.read(SHEET_LIMIT)
    except OSError:
        return ""
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def _find(reference: str, sheet: File, index: dict[str, File]) -> tuple[File | None, str]:
    """The referenced file, or an explanation of why it is missing."""
    reference = reference.replace("\\", "/")
    path = os.path.normpath(os.path.join(sheet.folder.path, reference))
    match = index.get(os.path.normcase(path).lower())
    try:
        os.stat(path)
    except (FileNotFoundError, NotADirectoryError):
        if match:
            return match, f"{sheet.name} asks for {reference}, but the file is called {match.name}"
        return None, f"{sheet.name} needs {reference}, which is not there"
    except (OSError, ValueError):
        pass                         # exists but cannot be checked: not evidence of a problem
    return match, ""


def _claim(lead: Entry, file: File, owner: dict[File, Entry]) -> bool:
    other = owner[file]
    if other is lead or len(other.files) > 1 and other.files[0] is not file:
        return False
    lead.absorb(other)
    for member in other.files:
        owner[member] = lead
    return True


def _join_sheet(sheet: File, owner: dict[File, Entry], index: dict[str, File]) -> None:
    lead = owner[sheet]
    stem = os.path.splitext(sheet.path)[0]
    for kind in COMPANIONS[sheet.type]:
        companion = index.get(os.path.normcase(f"{stem}.{kind}").lower())
        if companion:
            _claim(lead, companion, owner)
    if sheet.type not in ("cue", "gdi"):
        return

    tracks: list[tuple[str, set[str]]] = []         # file name, sector layouts used in it
    text = read_text(sheet)
    if sheet.type == "gdi":
        tracks = [(a or b, set()) for a, b in GDI_LINE.findall(text)]
    else:
        for quoted, bare, mode in CUE_LINE.findall(text):
            if mode and tracks:
                tracks[-1][1].add(mode.upper())
            elif not mode:
                tracks.append((quoted or bare, set()))
    for name, modes in tracks:
        file, problem = _find(name, sheet, index)
        if problem:
            lead.problems.append((MISSING, problem))
        if not file or file is sheet:
            continue
        _claim(lead, file, owner)
        raw = modes and all(m == "AUDIO" or m.endswith("/2352") for m in modes)
        if raw and file.type in ("bin", "img") and file.logical % 2352:
            lead.problems.append((PARTIAL, f"{file.name} stops part-way through a disc sector"))


def _join_playlist(playlist: File, owner: dict[File, Entry], index: dict[str, File]) -> None:
    lead = owner[playlist]
    for line in read_text(playlist).splitlines():
        name = line.strip()
        if not name or name.startswith("#") or "://" in name:
            continue
        name = re.sub(r"(\.(?:zip|7z))#.*$", r"\1", name, flags=re.I).split("|")[0]
        lead.discs += 1
        file, problem = _find(name, playlist, index)
        if problem:
            lead.problems.append((MISSING, problem))
        if file and file is not playlist:
            _claim(lead, file, owner)
    lead.via = "playlist"


def _join_discs(owner: dict[File, Entry]) -> None:
    """Group "Game (Disc 1)", "Game (Disc 2)": the naming used by Redump, No-Intro and TOSEC."""
    sets: dict[tuple, dict[str, Entry]] = {}
    for entry in dict.fromkeys(owner.values()):
        match = DISC.search(entry.name) if entry.game and not entry.discs else None
        if not match:
            continue
        home = entry.folder
        if DISC.search(home.name) and home.zone != SYSTEM:
            home = home.parent                       # one folder per disc
        title = DISC.sub("", os.path.splitext(entry.name)[0], count=1)
        key = (home, title.lower(), extension(entry.name))
        sets.setdefault(key, {}).setdefault(match[1].lower(), entry)
    for (home, _, _), discs in sets.items():
        if len(discs) < 2:
            continue
        first, *rest = (discs[n] for n in sorted(discs, key=lambda n: (len(n), n)))
        for entry in rest:
            first.absorb(entry)
            for file in entry.files:
                owner[file] = first
        first.name, first.folder = DISC.sub("", first.name, count=1), home
        first.discs, first.via = len(discs), "file names"
