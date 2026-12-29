# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
import struct
import zipfile

from test_games import cue

from memromry import health
from memromry.health import COMPRESS, EMPTY, MISSING, PARTIAL


def found(worker, kind):
    return [i.name for i in worker.issues if i.kind == kind]


def test_zero_byte_games(card):
    card.add("roms/snes/empty.sfc", b"")
    card.add("roms/snes/fine.sfc")
    card.add("roms/snes/images/art.png", b"")
    card.add("roms/snes/notes.txt", b"")
    card.add("roms/scummvm/game.scummvm", b"")        # an empty marker is normal here
    assert found(card.read(), EMPTY) == ["empty.sfc"]


def test_missing_cue_track(card):
    card.add("roms/psx/Game.cue", cue("Game.bin", "Gone.bin"))
    card.add("roms/psx/Game.bin", 2352)
    worker = card.read()
    issue, = worker.issues
    assert (issue.kind, issue.name) == (MISSING, "Game.cue")
    assert issue.notes == ["Game.cue needs Gone.bin, which is not there"]


def test_missing_playlist_disc(card):
    card.add("roms/psx/Saga.m3u", "Saga (Disc 1).chd\nSaga (Disc 2).chd\n")
    card.add("roms/psx/Saga (Disc 1).chd")
    issue, = card.read().issues
    assert "Saga (Disc 2).chd" in issue.notes[0]


def test_references_that_exist_are_not_flagged(card, tmp_path):
    outside = tmp_path / "elsewhere.chd"
    outside.write_bytes(b"x")
    card.add("roms/psx/A.m3u", f"sub\\a.chd\n{outside}\nhttp://example.test/x\n#EXTINF\n")
    card.add("roms/psx/sub/a.chd")
    card.add("roms/dreamcast/B.gdi", '2\n1 0 4 2352 track01.bin 0\n2 600 0 2352 "track 02.raw" 0\n')
    card.add("roms/dreamcast/track01.bin")
    card.add("roms/dreamcast/track 02.raw")
    worker = card.read()
    assert worker.issues == []
    assert next(s for s in worker.library.systems if s.name == "dreamcast").games == 1


def test_wrong_capitals_are_explained_where_they_matter(card):
    card.add("roms/psx/Game.cue", cue("GAME.BIN"))
    path = card.add("roms/psx/Game.bin", 2352)
    worker = card.read()
    if path.with_name("GAME.BIN").exists():           # this disk ignores capitals
        assert worker.issues == []
    else:
        assert "but the file is called Game.bin" in worker.issues[0].notes[0]
    assert worker.library.systems[0].games == 1


def test_interrupted_copies(card):
    for name in ("a.sfc.part", "b.sfc.filepart", ".c.sfc.Ab12Cd", ".d.txt.Ab12Cd", "e.sfc",
                 ".syncthing.f.sfc.tmp"):
        card.add(f"roms/snes/{name}")
    assert sorted(found(card.read(), PARTIAL)) == [
        ".c.sfc.Ab12Cd", ".syncthing.f.sfc.tmp", "a.sfc.part", "b.sfc.filepart"]


def test_track_that_stops_inside_a_sector(card):
    card.add("roms/psx/Cut.cue", cue("Cut.bin"))
    card.add("roms/psx/Cut.bin", 2352 * 3 + 5)
    card.add("roms/segacd/Data.cue", cue("Data.bin", mode="MODE1/2048"))
    card.add("roms/segacd/Data.bin", 2048 * 3)
    assert found(card.read(), PARTIAL) == ["Cut.cue"]


def test_truncated_archives_and_images(card, tmp_path):
    good = tmp_path / "good.zip"
    with zipfile.ZipFile(good, "w") as archive:
        archive.writestr("game.sfc", b"data" * 5000)
        archive.comment = b"a comment moves the index away from the end"
    data = good.read_bytes()
    chd = struct.pack(">8sII16xQQQ", b"MComprHD", 124, 5, 9000, 4000, 0)
    seven = b"7z\xbc\xaf\x27\x1c" + bytes(6) + struct.pack("<QQ", 900, 100) + bytes(4)
    cso = b"CISO" + struct.pack("<IQIBBH", 24, 4096, 2048, 1, 0, 0) + struct.pack("<3I", 36, 500, 1000)
    iso = bytearray(40 * 2048)
    iso[32768:32774] = b"\x01CD001"
    struct.pack_into("<I", iso, 32768 + 80, 40)
    struct.pack_into("<H", iso, 32768 + 128, 2048)
    short = bytearray(iso)
    struct.pack_into("<I", short, 32768 + 80, 4000)

    cases = {
        "ok.zip": (data, False), "cut.zip": (data[:-60], True), "notzip.zip": (b"plain", False),
        "ok.chd": (chd.ljust(5000, b"\0"), False), "cut.chd": (chd.ljust(3000, b"\0"), True),
        "ok.7z": (seven.ljust(1032, b"\0"), False), "cut.7z": (seven.ljust(700, b"\0"), True),
        "ok.cso": (cso.ljust(1000, b"\0"), False), "cut.cso": (cso.ljust(800, b"\0"), True),
        "ok.iso": (bytes(iso), False), "cut.iso": (bytes(short), True),
        "tiny.chd": (b"MC", False), "tiny.cso": (b"CISO", False),
    }
    for name, (content, bad) in cases.items():
        path = card.add(f"check/{name}", content)
        assert bool(health.truncated(str(path), len(content))) == bad, name


def test_savings_are_measured_not_assumed(card, monkeypatch):
    monkeypatch.setattr(health, "WORTH_COMPRESSING", 1_000_000)
    blank = bytes(1_176_000)
    card.add("roms/psx/Soft.cue", cue("Soft.bin"))
    card.add("roms/psx/Soft.bin", blank)
    card.add("roms/psx/Dense.cue", cue("Dense.bin"))
    card.add("roms/psx/Dense.bin", 1_176_000)          # random data cannot shrink
    card.add("roms/psx/Done.chd", blank)
    card.add("roms/snes/big.bin", blank)               # not a disc system
    worker = card.read()
    issue, = [i for i in worker.issues if i.kind == COMPRESS]
    assert issue.name == "Soft.cue"
    assert 0.9 * issue.size < issue.saving <= issue.size


def test_no_saving_offered_for_a_damaged_game(card, monkeypatch):
    monkeypatch.setattr(health, "WORTH_COMPRESSING", 1_000)
    card.add("roms/psx/Game.cue", cue("Game.bin", "Gone.bin"))
    card.add("roms/psx/Game.bin", bytes(235_200))
    assert [i.kind for i in card.read().issues] == [MISSING]
