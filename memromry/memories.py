# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""ROM's suggestions: plain rules that point at space worth getting back, and say why.

Every rule needs evidence. A game with no rating or no play history is never called bad or
forgotten. Favourites, protected games and games played a lot are left alone.
"""

from __future__ import annotations

import os
import statistics
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from . import gamelist
from .gamelist import UNKNOWN, Meta
from .health import COMPRESS, Issue
from .library import Entry, File, Folder, Library
from .platforms import SAVES, Platform
from .prefs import Prefs

FORGOTTEN, QUESTIONABLE, HEAVY = "forgotten", "questionable", "heavy"
COMPRESSED, PRECIOUS = "compressed", "precious"
KINDS = (FORGOTTEN, QUESTIONABLE, HEAVY, COMPRESSED, PRECIOUS)

MB = 1_000_000
LONG_AGO = timedelta(days=180)
RECENT = timedelta(days=30)
POOR = 0.5                              # two and a half stars out of five
OFTEN_PLAYS, OFTEN_SECONDS = 5, 5 * 3600
BIG_SHARE, BIG_MULTIPLE = 0.05, 2.5     # of the space in use; of the system's usual game
LEAST_SHARE = 0.01                      # below this, no multiple makes a game heavy
SAVE_FOLDERS = {"save", "saves", "savedata"}
NOT_GAMES = {"tools"}                   # sections that hold programs


@dataclass(eq=False)
class Game:
    key: str                            # path on the card, which is how choices are remembered
    name: str
    system: str
    size: int
    path: str
    discs: int = 0
    meta: Meta = UNKNOWN
    saves: int = 0                      # save files found under the game's name
    own_saves: bool = False             # a port that keeps saves in its own folder

    @property
    def played_often(self) -> bool:
        return (self.meta.plays or 0) >= OFTEN_PLAYS or (self.meta.seconds or 0) >= OFTEN_SECONDS


@dataclass(eq=False)
class Suggestion:
    kind: str
    game: Game
    reasons: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    saving: int = 0                     # space it would free; an estimate for compression


def collect(library: Library, platform: Platform) -> list[Game]:
    """Every game on the card, with whatever is known about it."""
    metas = gamelist.read(library, platform)
    saves = _saves(library, platform)
    found = []
    for system in library.systems:
        if system.name in NOT_GAMES:
            continue
        stack = [system]
        while stack:
            folder = stack.pop()
            if folder.is_game:
                found.append(_from_folder(folder, system, library, metas, saves))
                continue
            stack.extend(folder.folders)
            found += [_from_entry(entry, system, library, metas, saves) for entry in folder.entries
                      if entry.game and entry.files[0] not in library.counted_in]
    return found


def _from_entry(entry: Entry, system: Folder, library: Library, metas: dict[str, Meta],
                saves: dict[tuple[str, str], int]) -> Game:
    path = os.path.join(entry.folder.path, entry.files[0].name)
    meta = _merge(metas, [f.path for f in entry.files])
    stems = {_stem(entry.name), *(_stem(f.name) for f in entry.files)}
    return Game(key_of(path, library), meta.name or _stem(entry.name), system.name, entry.size,
                path, entry.discs, meta, sum(saves.get((system.name, s.lower()), 0) for s in stems))


def _from_folder(folder: Folder, system: Folder, library: Library, metas: dict[str, Meta],
                 saves: dict[tuple[str, str], int]) -> Game:
    others = [file.path for file, game in library.counted_in.items() if game is folder]
    path = folder.launcher.path if folder.launcher else folder.path
    meta = _merge(metas, [path, folder.path, *others])
    name = _stem(os.path.basename(path))
    own = any(file.category == SAVES or sub.name.lower() in SAVE_FOLDERS
              for sub in folder.walk() for file in sub.files)
    return Game(key_of(path, library), meta.name or name, system.name, folder.size, path, 0, meta,
                saves.get((system.name, name.lower()), 0), own)


def owner(file: File, games: Iterable[Game], library: Library) -> Game | None:
    """The game a file belongs to: on its own, as one of several files, or inside a folder."""
    paths = {file.path, *(os.path.join(entry.folder.path, entry.files[0].name)
                          for entry in file.folder.entries if file in entry.files)}
    folder = library.counted_in.get(file, file.folder)
    while folder:
        if folder.is_game:
            paths.add(folder.launcher.path if folder.launcher else folder.path)
        folder = folder.parent
    return next((game for game in games if game.path in paths), None)


def key_of(path: str, library: Library) -> str:
    return path[len(library.root.path):].strip("/")


def _stem(name: str) -> str:
    return os.path.splitext(name)[0]


def _merge(metas: dict[str, Meta], paths: Iterable[str]) -> Meta:
    result = UNKNOWN
    for path in paths:
        result = result | metas.get(path.lower(), UNKNOWN)
    return result


def _saves(library: Library, platform: Platform) -> dict[tuple[str, str], int]:
    """How many save files share a game's name, by (system, lower-case name)."""
    places = [(system.name, system) for system in library.systems]
    for folder in library.root.folders:
        if platform.folders.get(folder.name) == SAVES:
            places += [(sub.name, sub) for sub in folder.folders]
    found: dict[tuple[str, str], int] = defaultdict(int)
    for system, place in places:
        for sub in place.walk():
            for file in sub.files:
                if file.category == SAVES and not file.name.lower().endswith(".png"):
                    name = file.name.lower()        # "Game (USA).state1" belongs to "Game (USA)"
                    for cut in (i for i, letter in enumerate(name) if letter == "." and i):
                        found[system, name[:cut]] += 1
    return found


# The rules --------------------------------------------------------------------------------------

def worth_it(total: int) -> int:
    """The smallest game worth suggesting. Bigger cards need bigger games to matter."""
    return int(min(max(total * 0.002, 50 * MB), 250 * MB))


def suggest(games: list[Game], issues: Iterable[Issue], prefs: Prefs, used: int, total: int,
            now: datetime, system_name=str) -> dict[str, list[Suggestion]]:
    """Suggestions by kind, most space first. A game is offered for one kind of removal at most."""
    found: dict[str, list[Suggestion]] = {kind: [] for kind in KINDS}
    # A handheld's clock can be behind; the latest play proves it is at least that late.
    now = max([now, *(g.meta.last_played for g in games if g.meta.last_played)])
    sizes = defaultdict(list)
    for game in games:
        sizes[game.system].append(game.size)
    enough = worth_it(total)

    for game in games:
        precious = _precious(game, prefs)
        if precious:
            found[PRECIOUS].append(Suggestion(PRECIOUS, game, precious, _notes(game, now)))
        if (game.size < enough or game.meta.favourite or game.played_often
                or game.key in prefs.protected or game.key in prefs.dismissed):
            continue
        reasons = {FORGOTTEN: _forgotten(game, now), QUESTIONABLE: _questionable(game),
                   HEAVY: _heavy(game, sizes[game.system], used, system_name(game.system))}
        kind = next((k for k in (FORGOTTEN, QUESTIONABLE, HEAVY) if reasons[k]), None)
        if kind:
            why = [r for k in (kind, *reasons) for r in reasons[k] if r]
            found[kind].append(Suggestion(kind, game, list(dict.fromkeys(why)),
                                          _notes(game, now), game.size))

    by_path = {game.path: game for game in games}
    for issue in issues:
        game = by_path.get(issue.path) if issue.kind == COMPRESS else None
        if game and issue.saving >= enough / 5 and game.key not in prefs.protected \
                and game.key not in prefs.dismissed:
            notes = ["Nothing in the game is lost, and it can be turned back.",
                     "Keep the same file name so saves and artwork still match."]
            found[COMPRESSED].append(Suggestion(COMPRESSED, game, list(issue.notes),
                                                notes + _notes(game, now), issue.saving))
    for kind, suggestions in found.items():
        suggestions.sort(key=lambda s: (not _marked(s.game, prefs) if kind == PRECIOUS else 0,
                                        -(s.saving or s.game.size), s.game.name.lower()))
    return found


def potential(found: dict[str, list[Suggestion]]) -> int:
    """Space all the suggestions could free together, counting each game once."""
    most: dict[str, int] = {}
    for suggestion in (s for suggestions in found.values() for s in suggestions):
        most[suggestion.game.key] = max(most.get(suggestion.game.key, 0), suggestion.saving)
    return sum(most.values())


def _marked(game: Game, prefs: Prefs) -> bool:
    return game.meta.favourite or game.key in prefs.protected


def _precious(game: Game, prefs: Prefs) -> list[str]:
    reasons = []
    if game.key in prefs.protected:
        reasons.append("You protected it.")
    if game.meta.favourite:
        reasons.append("One of your favourites.")
    if game.played_often:
        reasons.append(f"You play it a lot: {_played(game.meta)}.")
    if game.saves or game.own_saves:
        reasons.append("Has save data.")
    return reasons


def _forgotten(game: Game, now: datetime) -> list[str]:
    last = game.meta.last_played
    if not last or now - last < LONG_AGO:
        return []
    months = round((now - last).days / 30.4)
    ago = f"{months} months" if months < 24 else f"{months // 12} years"
    return [f"Last played in {last:%B %Y}, about {ago} ago."]


def _questionable(game: Game) -> list[str]:
    rating = game.meta.rating
    if rating is None or rating > POOR:
        return []
    return [f"Rated {rating * 5:.1f} out of 5 in its scraped details."]


def _heavy(game: Game, sizes: list[int], used: int, system: str) -> list[str]:
    reasons = []
    share = game.size / used if used else 0
    if share >= BIG_SHARE:
        reasons.append(f"Takes up {share:.0%} of all the space in use.")
    others = sorted(sizes)
    others.remove(game.size)
    usual = statistics.median(others) if len(others) >= 4 else 0
    if usual and share >= LEAST_SHARE and game.size >= usual * BIG_MULTIPLE:
        times = game.size / usual
        reasons.append(f"{times:.0f} times the size of a typical {system} game."
                       if times >= 3 else f"Over twice the size of a typical {system} game.")
    return reasons


def _played(meta: Meta) -> str:
    parts = []
    if meta.plays:
        parts.append("once" if meta.plays == 1 else f"{meta.plays} times")
    if (meta.seconds or 0) >= 3600:
        hours = meta.seconds // 3600
        parts.append(f"{hours} hour{'' if hours == 1 else 's'} in total")
    return ", ".join(parts)


def _notes(game: Game, now: datetime) -> list[str]:
    """Things to weigh up that are not reasons in themselves."""
    notes, meta = [], game.meta
    if game.saves:
        notes.append(f"It has {game.saves} save file{'' if game.saves == 1 else 's'}. Keep those safe.")
    elif game.own_saves:
        notes.append("Its saves are inside its own folder, so they would go with it.")
    else:
        notes.append("No save found under its name, but some systems store saves another way.")
    if meta.last_played and now - meta.last_played < RECENT:
        notes.append("You played it in the last month.")
    if not meta.plays and not meta.last_played:
        notes.append("There is no play history for it. That does not mean you never played it.")
    elif played := _played(meta):
        notes.append(f"Played {played}.")
    if game.discs > 1:
        notes.append(f"Its {game.discs} discs are counted together.")
    return notes
