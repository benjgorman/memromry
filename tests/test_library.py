# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
import os

import pytest

from memromry.library import Cancelled, Progress, scan
from memromry.platforms import ART, BIOS, GAMES, OTHER, SAVES, THEMES
from memromry.screens import Browse, Systems


def system(worker, name):
    return next(s for s in worker.library.systems if s.name == name)


def test_empty_library(card):
    worker = card.read()
    assert worker.library.systems == []
    assert worker.library.games == 0
    assert worker.library.largest() == []
    assert worker.issues == []


def test_folders_with_only_housekeeping_files_are_not_listed(card):
    card.add("roms/nes/_info.txt", "info")
    card.add("roms/snes/gamelist.xml", "<gameList/>")
    (card.root / "roms/gb").mkdir()
    library = card.read().library
    assert library.systems == []
    assert library.empty_systems == 3


def test_missing_roms_folder(card):
    (card.root / "roms").rmdir()
    assert card.read().library.systems == []


def test_nested_directories(card):
    card.add("roms/snes/a.sfc", 5000)
    card.add("roms/snes/hacks/b.sfc", 6000)
    card.add("roms/snes/hacks/deep/er/c.sfc", 7000)
    snes = system(card.read(), "snes")
    assert (snes.games, snes.count, snes.logical) == (3, 3, 18000)
    hacks = next(f for f in snes.folders if f.name == "hacks")
    assert (hacks.count, hacks.logical) == (2, 13000)


def test_every_file_is_in_exactly_one_category(card):
    files = {
        "roms/snes/a.sfc": GAMES, "roms/snes/a.srm": SAVES, "roms/snes/a.state1": SAVES,
        "roms/snes/images/a.png": ART, "roms/snes/videos/a.mp4": ART,
        "roms/snes/box.png": ART, "roms/snes/gamelist.xml": OTHER, "roms/snes/._a.sfc": OTHER,
        "roms/pico8/cart.png": GAMES, "roms/ports/game/images/tile.png": GAMES,
        "bios/gba_bios.bin": BIOS, "bios/images/x.png": BIOS, "saves/snes/a.srm": SAVES,
        "themes/dark/art.png": THEMES, "decorations/bezel.png": THEMES,
        "system/configs/emulationstation/themes/old/x.png": THEMES,
        "system/configs/emulationstation/es_settings.cfg": OTHER,
        "screenshots/1.png": ART, "music/a.ogg": OTHER, "loose.txt": OTHER,
    }
    for path in files:
        card.add(path, 3000)
    library = card.read().library
    found = {os.path.relpath(f.path, card.root): f.category
             for folder in library.root.walk() for f in folder.files}
    assert found == files


def test_totals_add_up(card):
    for path in ("roms/snes/a.sfc", "roms/snes/images/a.png", "bios/b.bin", "saves/c.srm"):
        card.add(path, 70_000)
    library = card.read().library
    on_disk = 0
    for folder, names, files in os.walk(card.root):
        on_disk += sum(os.lstat(os.path.join(folder, n)).st_blocks * 512 for n in names + files)
    assert sum(library.usage[library.root.dev].values()) == on_disk
    assert not library.estimated


def test_logical_and_allocated_sizes_are_separate(card):
    path = card.add("roms/nes/small.nes", 10)
    entry = system(card.read(), "nes").entries[0]
    assert entry.logical == 10
    assert entry.size == path.stat().st_blocks * 512 > 10


def test_disk_use_is_estimated_when_the_filesystem_does_not_report_it(card):
    card.add("roms/nes/small.nes", 10)
    worker = card.read(trust_blocks=False)
    assert worker.library.estimated
    assert system(worker, "nes").size == worker.storage.volumes[0].cluster


def test_hard_links_are_counted_once(card):
    first = card.add("roms/snes/a.sfc", 50_000)
    os.link(first, card.root / "roms/snes/b.sfc")
    snes = system(card.read(), "snes")
    assert snes.count == 2
    assert snes.size == first.stat().st_blocks * 512


def test_symbolic_links_are_never_followed(card, tmp_path):
    card.add("roms/snes/a.sfc", 4000)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "big.sfc").write_bytes(bytes(90_000))
    os.symlink(card.root, card.root / "roms/snes/loop")
    os.symlink(outside, card.root / "roms/elsewhere")
    os.symlink(outside / "big.sfc", card.root / "roms/snes/big.sfc")
    os.symlink("nowhere", card.root / "roms/snes/broken.sfc")
    worker = card.read()
    assert [s.name for s in worker.library.systems] == ["snes"]
    assert system(worker, "snes").count == 1
    assert worker.library.links == 4


@pytest.mark.skipif(os.geteuid() == 0, reason="root can read everything")
def test_unreadable_folder_is_reported_and_the_rest_is_read(card):
    card.add("roms/snes/a.sfc")
    hidden = card.add("roms/nes/secret/b.nes").parent
    hidden.chmod(0)
    try:
        worker = card.read()
    finally:
        hidden.chmod(0o755)
    assert [(p, why) for p, why in worker.library.unreadable] == [(str(hidden), "Permission denied")]
    assert system(worker, "snes").games == 1


def test_unavailable_storage(card):
    from memromry.worker import Worker
    worker = Worker(card.platform, str(card.root / "gone")).start()
    worker._thread.join(5)
    assert worker.done and worker.library is None
    assert worker.error == "No such file or directory"


def test_scan_can_be_cancelled(card):
    card.add("roms/snes/a.sfc")
    progress = Progress()
    progress.cancelled = True
    with pytest.raises(Cancelled):
        scan(card.platform, {}, progress=progress)


def test_file_names_that_are_not_valid_text(card):
    name = b"bad\xff\n.sfc" if os.uname().sysname == "Linux" else "bad\n.sfc".encode()
    folder = card.root / "roms/snes"
    folder.mkdir()
    try:
        with open(os.path.join(os.fsencode(folder), name), "wb") as handle:
            handle.write(b"x")
    except OSError:
        pytest.skip("this filesystem refuses the name")
    assert system(card.read(), "snes").games == 1


def test_sorting(card):
    card.add("roms/snes/b.sfc", 90_000)
    card.add("roms/nes/Zed.nes", 10)
    card.add("roms/nes/alpha.nes", 10)
    card.add("roms/nes/beta.nes", 30_000)
    worker = card.read()
    systems = Systems(worker.library.systems)
    orders = []
    for index in range(3):
        systems.sort = index
        systems._sort()
        orders.append([s.name for s in systems.rows])
    assert systems.sorts == ("size", "name", "files")
    assert orders == [["snes", "nes"], ["nes", "snes"], ["nes", "snes"]]
    files = Browse(system(worker, "nes"), "NES")
    assert files.rows[0].name == "beta.nes"
    files.sort = 1
    files._sort()
    assert [r.name for r in files.rows] == ["alpha.nes", "beta.nes", "Zed.nes"]


def test_largest_files(card):
    card.add("roms/snes/small.sfc", 5_000)
    card.add("bios/big.bin", 200_000)
    card.add("roms/nes/medium.nes", 60_000)
    assert [f.name for f in card.read().library.largest(2)] == ["big.bin", "medium.nes"]
