# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
from memromry.systems import load


def only(worker, name="psx"):
    return next(s for s in worker.library.systems if s.name == name)


def names(folder):
    return sorted(e.name for e in folder.entries)


def cue(*files, mode="MODE2/2352"):
    return "".join(f'FILE "{f}" BINARY\n  TRACK {i:02} {mode if i == 1 else "AUDIO"}\n'
                   for i, f in enumerate(files, 1))


def test_cue_and_its_tracks_are_one_game(card):
    card.add("roms/psx/Game.cue", cue("Game (Track 1).bin", "Game (Track 2).bin"))
    card.add("roms/psx/Game (Track 1).bin", 23520)
    card.add("roms/psx/Game (Track 2).bin", 23520)
    psx = only(card.read())
    assert (psx.games, psx.count, names(psx)) == (1, 3, ["Game.cue"])
    assert psx.logical == sum(f.logical for e in psx.entries for f in e.files)


def test_playlist_groups_discs_of_any_name(card):
    card.add("roms/psx/Saga.m3u", "\ufeff# comment\none.chd\r\ntwo.cue\n\n")
    card.add("roms/psx/one.chd")
    card.add("roms/psx/two.cue", cue("two.bin"))
    card.add("roms/psx/two.bin", 2352)
    psx = only(card.read())
    assert (psx.games, psx.count, names(psx)) == (1, 4, ["Saga.m3u"])
    entry = psx.entries[0]
    assert (entry.discs, entry.via, entry.problems) == (2, "playlist", [])


def test_playlist_pointing_into_folders_does_not_count_twice(card):
    card.add("roms/psx/Saga.m3u", "Saga/d1.chd\n.discs/d2.chd\n")
    card.add("roms/psx/Saga/d1.chd", 9000)
    card.add("roms/psx/.discs/d2.chd", 9000)
    psx = only(card.read())
    assert (psx.games, psx.count) == (1, 3)
    assert all(f.size == f.count == 0 for f in psx.folders)
    assert psx.size == psx.entries[0].size


def test_disc_names_group_without_a_playlist(card):
    for path in ("Tale (USA) (Disc 1).chd", "Tale (USA) (Disc 2).chd", "Tale (Europe) (Disc 1).chd",
                 "Other (Disc 1).chd", "Moon (Disc 1)/Moon (Disc 1).chd",
                 "Moon (Disc 2)/Moon (Disc 2).chd"):
        card.add(f"roms/psx/{path}")
    psx = only(card.read())
    assert names(psx) == ["Moon.chd", "Other (Disc 1).chd", "Tale (Europe) (Disc 1).chd",
                          "Tale (USA).chd"]
    assert psx.games == 4
    tale = next(e for e in psx.entries if e.name == "Tale (USA).chd")
    assert (tale.discs, tale.via, len(tale.files)) == (2, "file names", 2)


def test_only_playable_types_count_as_games(card):
    for name in ("a.sfc", "b.zip", "readme.txt", ".hidden.sfc", "images/c.sfc", "assets/d.sfc"):
        card.add(f"roms/snes/{name}")
    snes = only(card.read(), "snes")
    assert (snes.games, snes.count) == (2, 6)


def test_ports_count_launchers_not_game_data(card):
    for name in ("Game.sh", "game/run.sh", "game/data.bin"):
        card.add(f"roms/ports/{name}")
    ports = only(card.read(), "ports")
    assert (ports.games, ports.count) == (1, 3)


def test_a_folder_can_be_a_game(card):
    card.add("roms/dos/Quest.pc/QUEST.EXE")
    card.add("roms/dos/Quest.pc/data/extra.zip")
    dos = only(card.read(), "dos")
    assert (dos.games, dos.count) == (1, 2)


def test_unknown_system_shows_files_without_guessing_games(card):
    card.add("roms/mystery/a.xyz")
    mystery = only(card.read(), "mystery")
    assert (mystery.games, mystery.count) == (0, 1)


def test_firmware_list_overrides_the_builtin_one(tmp_path):
    config = tmp_path / "es_systems.cfg"
    config.write_text("""<?xml version="1.0"?><systemList>
      <system><fullname>Super NES &amp; more</fullname><name>snes</name>
        <path>/userdata/roms/snes</path><extension>.sfc .SFC .new</extension></system>
      <system><name>nopath</name></system></systemList>""")
    systems = load([str(config), str(tmp_path / "absent.cfg")])
    assert systems["snes"].name == "Super NES & more"
    assert systems["snes"].types == {"sfc", "new"}
    assert "gba" in systems and "nopath" not in systems


def test_extra_lists_add_and_replace_systems(tmp_path):
    entry = "<systemList><system><fullname>{}</fullname><path>/r/{}</path><extension>{}</extension></system></systemList>"
    (tmp_path / "es_systems.cfg").write_text(entry.format("Wii", "wii", ".iso"))
    (tmp_path / "es_systems_a.cfg").write_text(entry.format("Wii ports", "wii", ".sh"))
    (tmp_path / "es_systems_b.cfg").write_text(entry.format("Xbox", "xbox", ".sh"))
    systems = load([str(tmp_path / "es_systems.cfg"), str(tmp_path / "es_systems_*.cfg")])
    assert (systems["wii"].name, systems["wii"].types) == ("Wii ports", {"sh"})
    assert systems["xbox"].name == "Xbox"


def test_damaged_firmware_list_is_ignored(tmp_path):
    config = tmp_path / "es_systems.cfg"
    config.write_text("<systemList><system>")
    assert "snes" in load([str(config)])
