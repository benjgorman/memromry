# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""Play history, ratings and the suggestions that are built on them."""

import json
import os
from dataclasses import replace
from datetime import datetime, timedelta

import pytest

from memromry import gamelist, memories
from memromry.gamelist import UNKNOWN, Meta
from memromry.health import COMPRESS, Issue
from memromry.memories import COMPRESSED, FORGOTTEN, HEAVY, PRECIOUS, QUESTIONABLE, Game
from memromry.prefs import Prefs

NOW = datetime(2026, 12, 29, 12)
MB, GB = 1_000_000, 1_000_000_000


def listing(*games):
    return "<gameList>" + "".join(
        "<game>" + "".join(f"<{tag}>{value}</{tag}>" for tag, value in game.items()) + "</game>"
        for game in games) + "</gameList>"


def read(card):
    worker = card.read()
    return {os.path.basename(path): meta
            for path, meta in gamelist.read(worker.library, card.platform).items()}


def game(name="game", size=500 * MB, system="psx", **known):
    return Game(f"roms/{system}/{name}", name, system, size, f"/card/roms/{system}/{name}",
                meta=Meta(**known))


def suggest(games, issues=(), prefs=None, used=60 * GB, total=128 * GB, now=NOW):
    return memories.suggest(games, issues, prefs or Prefs(), used, total, now)


def names(found, kind):
    return [s.game.name for s in found[kind]]


# What EmulationStation recorded ------------------------------------------------------------------

def test_reads_ratings_history_and_favourites(card):
    card.add("roms/snes/a.sfc")
    card.add("roms/snes/gamelist.xml", listing(
        {"path": "./a.sfc", "name": "A Game", "rating": "0.8", "playcount": "3", "gametime": "4000",
         "lastplayed": "20261220T201500", "favorite": "true"}))
    assert read(card)["a.sfc"] == Meta("A Game", 0.8, 3, datetime(2026, 12, 20, 20, 15), 4000, True)


@pytest.mark.parametrize("details", [
    {}, {"rating": "-1", "playcount": "0", "gametime": "0"}, {"rating": "0"}, {"rating": "7"},
    {"rating": "", "lastplayed": ""}, {"rating": "good", "playcount": "many", "lastplayed": "yesterday"},
    {"lastplayed": "20200403T010203"},          # before KNULLI existed: the clock was wrong
    {"favorite": "false"}])
def test_missing_or_nonsensical_values_are_unknown(card, details):
    card.add("roms/snes/a.sfc")
    card.add("roms/snes/gamelist.xml", listing({"path": "./a.sfc", **details}))
    assert read(card)["a.sfc"] == UNKNOWN


def test_a_damaged_list_keeps_what_came_before_the_damage(card):
    card.add("roms/snes/a.sfc")
    card.add("roms/snes/gamelist.xml",
             "<gameList><game><path>./a.sfc</path><rating>0.4</rating></game><game><path>./b")
    assert read(card)["a.sfc"].rating == 0.4


def test_recent_changes_count_only_if_they_belong_to_the_current_list(card):
    card.add("roms/snes/a.sfc")
    old = listing({"path": "./a.sfc", "playcount": "1"})
    card.add("roms/snes/gamelist.xml", old)
    change = "system/configs/emulationstation/recovery/snes/a.xml"
    card.add(change, listing({"path": "./a.sfc", "playcount": "9"}).replace(
        "<gameList>", f'<gameList parentHash="{len(old)}">'))
    assert read(card)["a.sfc"].plays == 9
    card.add(change, listing({"path": "./a.sfc", "playcount": "9"}).replace(
        "<gameList>", '<gameList parentHash="5">'))
    assert read(card)["a.sfc"].plays == 1


def test_finds_saves_and_joins_the_discs_of_one_game(card):
    for disc in (1, 2):
        card.add(f"roms/psx/Quest (Disc {disc}).chd")
    card.add("roms/psx/Alone.chd")
    card.add("roms/psx/gamelist.xml", listing(
        {"path": "./Quest (Disc 1).chd", "playcount": "2", "lastplayed": "20260101T000000"},
        {"path": "./Quest (Disc 2).chd", "playcount": "1", "lastplayed": "20260301T000000"}))
    card.add("saves/psx/Quest (Disc 1).srm")
    card.add("saves/psx/Quest (Disc 1).state1")
    card.add("saves/psx/Quest (Disc 1).state1.png")
    games = {g.name.split(" (")[0]: g for g in card.read().games}
    assert (games["Quest"].discs, games["Quest"].saves, games["Quest"].meta.plays) == (2, 2, 3)
    assert games["Quest"].meta.last_played == datetime(2026, 3, 1)
    assert games["Alone"].saves == 0


def test_any_file_leads_to_the_game_it_belongs_to(card):
    card.add("roms/psx/Two.cue", 'FILE "Two.bin" BINARY')
    track = card.add("roms/psx/Two.bin")
    card.add("roms/ports/Big Port.sh", f"cd {card.root}/roms/ports/bigport\n./run")
    data = card.add("roms/ports/bigport/data/huge.pak")
    lone = card.add("roms/snes/readme.txt")
    worker = card.read()
    files = {f.path: f for folder in worker.library.root.walk() for f in folder.files}

    def owner(path):
        return memories.owner(files[str(path)], worker.games, worker.library)
    assert owner(track).key == "roms/psx/Two.cue"
    assert owner(data) and owner(data).system == "ports"
    assert owner(lone) is None


# The rules --------------------------------------------------------------------------------------

def test_nothing_known_means_nothing_said():
    found = suggest([game(f"g{n}") for n in range(8)])
    assert not any(found.values())


def test_forgotten_needs_a_play_date_and_a_long_time():
    found = suggest([game("old", last_played=NOW - timedelta(days=400), plays=1),
                     game("recent", last_played=NOW - timedelta(days=20), plays=1),
                     game("undated", plays=1)])
    assert names(found, FORGOTTEN) == ["old"]
    assert "13 months ago" in found[FORGOTTEN][0].reasons[0]


def test_a_clock_that_runs_behind_makes_nothing_look_forgotten_or_new():
    behind = datetime(2024, 1, 1)
    games = [game("old", last_played=datetime(2025, 1, 1)), game("new", last_played=datetime(2026, 12, 1))]
    assert names(suggest(games, now=behind), FORGOTTEN) == ["old"]


def test_only_a_real_rating_makes_a_game_questionable():
    found = suggest([game("poor", rating=0.4), game("fine", rating=0.55), game("unrated")])
    assert names(found, QUESTIONABLE) == ["poor"]
    assert "2.0 out of 5" in found[QUESTIONABLE][0].reasons[0]


def test_heavy_compares_with_the_card_and_with_the_system():
    usual = [game(f"g{n}", 300 * MB) for n in range(5)]
    assert names(suggest([*usual, game("whale", 900 * MB)]), HEAVY) == ["whale"]
    assert names(suggest([*usual, game("whale", 900 * MB)], used=4 * GB), HEAVY)[0] == "whale"
    assert names(suggest([game("only", 4 * GB)]), HEAVY) == ["only"]
    # Four times its neighbours, but far too small a share of the card to matter.
    small = [game(f"s{n}", 15 * MB, "n64") for n in range(5)]
    assert not suggest([*small, game("minnow", 67 * MB, "n64")], used=27 * GB, total=32 * GB)[HEAVY]
    # Two games are not enough to say what is usual.
    assert not suggest([game("a", 300 * MB), game("b", 900 * MB)])[HEAVY]


def test_small_games_are_never_worth_mentioning():
    tiny = game("tiny", 40_000, "nes", rating=0.1, last_played=datetime(2024, 5, 1), plays=1)
    assert not any(suggest([tiny]).values())
    assert memories.worth_it(8 * GB) == 50 * MB
    assert memories.worth_it(1000 * GB) == 250 * MB


@pytest.mark.parametrize("known", [{"favourite": True}, {"plays": 12}, {"seconds": 40_000}])
def test_favourites_and_regulars_are_precious_and_left_alone(known):
    found = suggest([game("loved", 9 * GB, rating=0.2, last_played=datetime(2024, 6, 1), **known)])
    assert names(found, PRECIOUS) == ["loved"]
    assert not any(found[kind] for kind in (FORGOTTEN, QUESTIONABLE, HEAVY))


def test_protected_and_dismissed_games_are_left_alone():
    poor = game("poor", rating=0.2)
    squash = [Issue(COMPRESS, "poor", "psx", poor.path, poor.size, ["Uncompressed."], 200 * MB)]
    prefs = Prefs()
    assert names(suggest([poor], squash, prefs), COMPRESSED) == ["poor"]
    prefs.flip(prefs.protected, poor.key, poor.name)
    found = suggest([poor], squash, prefs)
    assert names(found, PRECIOUS) == ["poor"] and not found[QUESTIONABLE] and not found[COMPRESSED]
    prefs.flip(prefs.protected, poor.key, poor.name)
    prefs.flip(prefs.dismissed, poor.key, poor.name)
    assert not any(suggest([poor], squash, prefs).values())


def test_a_game_is_offered_once_with_every_reason():
    found = suggest([game("both", 9 * GB, rating=0.2, last_played=datetime(2025, 1, 1))])
    assert names(found, FORGOTTEN) == ["both"]
    assert not found[QUESTIONABLE] and not found[HEAVY]
    assert len(found[FORGOTTEN][0].reasons) == 3


def test_space_is_not_counted_twice():
    poor = game("poor", rating=0.2)
    squash = [Issue(COMPRESS, "poor", "psx", poor.path, poor.size, ["Uncompressed."], 200 * MB)]
    assert memories.potential(suggest([poor], squash)) == poor.size


def test_saves_and_missing_history_are_pointed_out():
    saved = replace(game("saved", rating=0.2), saves=1)
    notes = " ".join(suggest([saved])[QUESTIONABLE][0].notes)
    assert "1 save file." in notes and "does not mean you never played it" in notes


# Remembering choices ------------------------------------------------------------------------------

def test_choices_are_remembered(tmp_path):
    path = tmp_path / "configs" / "memromry" / "settings.json"
    prefs = Prefs(str(path))
    assert not path.exists()                    # nothing is written until something changes
    prefs.calm, prefs.chatty = True, False
    assert prefs.flip(prefs.protected, "roms/snes/\u6771\udcff.sfc", "Odd name")
    again = Prefs(str(path))
    assert (again.calm, again.chatty, list(again.protected.values())) == (True, False, ["Odd name"])
    assert os.listdir(path.parent) == ["settings.json"]


@pytest.mark.parametrize("content", ["", "{", "[]", "null", '{"protected": 5, "comments": "x"}'])
def test_damaged_settings_are_ignored(tmp_path, content):
    path = tmp_path / "settings.json"
    path.write_text(content)
    prefs = Prefs(str(path))
    assert prefs.chatty and not prefs.calm and prefs.protected == {}


def test_choices_that_cannot_be_saved_still_work(tmp_path):
    (tmp_path / "file").write_text("in the way")
    prefs = Prefs(str(tmp_path / "file" / "settings.json"))
    assert prefs.flip(prefs.dismissed, "a", "A") and not prefs.saved
    assert prefs.dismissed == {"a": "A"}


def test_the_settings_file_is_plain_to_read(tmp_path):
    prefs = Prefs(str(tmp_path / "settings.json"))
    prefs.save()
    assert set(json.loads((tmp_path / "settings.json").read_text())) == {
        "reduced_motion", "comments", "protected", "dismissed"}
