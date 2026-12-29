# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""Find the game behind a launch script.

Native ports are listed by a small .sh file, while the game itself sits in another folder:
beside the script, in another section, or outside roms altogether. The script says where,
because it changes into that folder to start the game. Scripts are read, never run.
"""

from __future__ import annotations

import itertools
import os
import re

from .games import TOP_LEVEL_ONLY, read_text
from .library import INSIDE, SYSTEM, File, Folder, Library, on_this_card, recategorise
from .platforms import GAMES, OTHER, Platform
from .systems import System

WORD = r"""((?:"[^"\n]*"|'[^'\n]*'|[^\s;&|()"'])+)"""
START = r"(?:^|[;&|({!]|\b(?:then|do|else|if)\b)\s*"         # where a command can begin
HERE = re.compile(r"""\$\(\s*dirname\s+(?:--\s+)?"?(?:\$0|\$\{0\}|\$\{?BASH_SOURCE(?:\[0\])?\}?|"""
                  r"""\$\(\s*(?:readlink|realpath)[^()]*\))"?\s*\)|\$\{0%/\*\}""")
CD_PWD = re.compile(r"\$\(\s*cd\s+" + WORD + r"\s*(?:&&|;)\s*pwd(?:\s+-P)?\s*\)")
ASSIGN = re.compile(r"^\s*(?:export\s+|local\s+|readonly\s+)?(\w+)=" + WORD)
CD = re.compile(START + r"cd\s+(?:--\s+)?" + WORD)
RUN = re.compile(START + r"(?:exec\s+)?(?:(?:/usr)?(?:/bin/)?(?:ba)?sh\s+)?" + WORD)
VARIABLE = re.compile(r"\$(?:\{(\w+)\}|(\w+))")
MAX_VALUES, MAX_HOPS = 8, 3


def attach(library: Library, systems: dict[str, System], platform: Platform) -> None:
    """Move each game folder next to the launcher that starts it, so it is counted there."""
    launchers = {file: system for system in library.systems for file in system.files
                 if file.type == "sh" and file.category == GAMES and not file.name.startswith(".")
                 and system.name in systems and "sh" in systems[system.name].types}
    if not launchers:
        return
    folders = {f.path.lower(): f for f in library.root.walk()}
    scripts = {f.path.lower(): f for f in launchers}

    wanted: dict[Folder, list[tuple[File, File]]] = {}      # game folder -> (launcher, last script)
    for file in launchers:
        script, seen = file, set()
        while script and script not in seen and len(seen) <= MAX_HOPS:
            seen.add(script)
            places, following = _follow(script, library, platform)
            game = next((folders[p] for p in places if p in folders
                         and _is_game_folder(folders[p], library, platform)), None)
            if game:
                wanted.setdefault(game, []).append((file, script))
                break
            script = next((scripts[p] for p in following if p in scripts), None)

    def order(file: File) -> tuple:
        """A console's own section comes before the general ones, which often list the same port."""
        return launchers[file].name in TOP_LEVEL_ONLY, launchers[file].name, file.name.lower()

    for game, claims in sorted(wanted.items(), key=lambda item: item[0].path):
        if len({_stem(script) for _, script in claims}) > 1:
            continue                        # several games share it, so it belongs to none of them
        owner = _system_of(game)
        files = sorted((file for file, _ in claims if owner in (None, launchers[file])
                        or launchers[file].name not in TOP_LEVEL_ONLY), key=order)
        if not files or any(folder.launcher for folder in _above(game)):
            continue
        home = launchers[files[0]]
        game.launcher = files[0]
        _move(game, home)
        recategorise(library, game, home, systems)
        for file, _ in claims:
            if file is not files[0]:
                library.counted_in[file] = game


def _stem(file: File) -> str:
    return os.path.splitext(file.name)[0].lower()


def _follow(script: File, library: Library, platform: Platform) -> tuple[list[str], list[str]]:
    """The folders a script changes into and the scripts it runs, as lower-case paths."""
    here = script.folder.path
    text = HERE.sub(lambda _: here, read_text(script))
    text = CD_PWD.sub(lambda match: match[1].strip("\"'"), text)
    roms = os.path.join(platform.root, platform.roms)
    known = {"directory": [roms.strip("/")]}                # set by PortMaster for its ports
    places, scripts, current = [], [], ""
    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            continue
        if match := ASSIGN.match(line):
            values = known.setdefault(match[1], [])
            values += [v for v in _expand(match[2], known) if v not in values]
            del values[MAX_VALUES:]
        for found, pattern in ((places, CD), (scripts, RUN)):
            for match in pattern.finditer(line):
                for value in _expand(match[1], known):
                    path = os.path.join(current, value)
                    if not path.startswith("/"):
                        continue
                    path = os.path.normpath(path)
                    if pattern is CD:
                        current = path
                    found.append(on_this_card(path, library, platform).lower())
    return places, scripts


def _expand(word: str, known: dict[str, list[str]]) -> list[str]:
    """Every value a word can have, given the variables seen so far."""
    word = re.sub(r"[\"']", "", word)
    names = list(dict.fromkeys(a or b for a, b in VARIABLE.findall(word)))
    if any(name not in known for name in names):
        return []
    results = []
    for values in itertools.islice(itertools.product(*(known[n] for n in names)), MAX_VALUES):
        chosen = dict(zip(names, values))
        result = VARIABLE.sub(lambda match: chosen[match[1] or match[2]], word)
        if "$" not in result and "`" not in result:
            results.append(result)
    return results


def _above(folder: Folder) -> list[Folder]:
    found = []
    while folder.parent:
        folder = folder.parent
        found.append(folder)
    return found


def _system_of(folder: Folder) -> Folder | None:
    return next((f for f in _above(folder) if f.zone == SYSTEM), None)


def _is_game_folder(folder: Folder, library: Library, platform: Platform) -> bool:
    """Not a folder with a job of its own, such as saves, nor one that contains such a folder."""
    if folder.zone not in (INSIDE, OTHER) or not folder.parent:
        return False
    inside = folder.path[len(library.root.path):].strip("/") + "/"
    return not any(known.startswith(inside) for known in (*platform.folders, platform.roms))


def _move(folder: Folder, home: Folder) -> None:
    for up in _above(folder):
        up.size, up.logical, up.count = (up.size - folder.size, up.logical - folder.logical,
                                         up.count - folder.count)
    folder.parent.folders.remove(folder)
    folder.parent = home
    home.folders.append(folder)
    for up in _above(folder):
        up.size, up.logical, up.count = (up.size + folder.size, up.logical + folder.logical,
                                         up.count + folder.count)
