# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""Native ports: a small script in one place, the game somewhere else."""

from dataclasses import replace

import pytest

from memromry import launchers, library, systems
from memromry.platforms import GAMES, OTHER, SAVES

SECTIONS = "<systemList>" + "".join(
    f"<system><fullname>{name}</fullname><path>/userdata/roms/{folder}</path>"
    "<extension>.sh</extension></system>"
    for folder, name in (("wii", "Nintendo Wii"), ("xbox", "Microsoft Xbox"))) + "</systemList>"

OUTSIDE = """#!/bin/bash
# cd /userdata/roms/ports/decoy
ports={root}/native
[ -f "$ports/common/env.sh" ] || {{ echo "missing"; exit 1; }}
cd "$ports/{game}" && . "$ports/common/env.sh" && mkdir -p saves || exit 1
run ./{game}
"""
BESIDE = """#!/bin/bash
GAMEDIR="$(cd "$(dirname "$0")/{game}" && pwd)"
LAUNCHER="$(cd "$(dirname "$0")" && pwd)/$(basename "$0")"
cd "$GAMEDIR" || exit 1
./{game}
"""
PORTMASTER = """#!/bin/bash
if [ -d "/opt/tools/PortMaster/" ]; then
  controlfolder="/opt/tools/PortMaster"
else
  controlfolder="$XDG_DATA_HOME/PortMaster"
fi
source $controlfolder/control.txt
GAMEDIR=/$directory/ports/{game}
cd $GAMEDIR
"""


@pytest.fixture
def ports(card):
    lists = card.root.parent / "es_systems.cfg"
    lists.write_text(SECTIONS)
    card.platform = replace(card.platform, es_systems=(str(lists),))
    return card


def section(worker, name):
    return next(s for s in worker.library.systems if s.name == name)


def rows(folder):
    return sorted([f.title for f in folder.folders if f.count] + [e.name for e in folder.entries])


def counted_once(worker):
    """Every file is in exactly one list, and the totals agree with the files."""
    lib = worker.library
    files = [f for folder in lib.root.walk() for f in folder.files]
    listed = [f for s in lib.systems for sub in s.walk() for e in sub.entries for f in e.files]
    assert len(files) == len(set(files)) and len(listed) == len(set(listed))
    assert sum(s.size for s in lib.systems) == sum(f.size for f in listed)
    assert lib.root.size == sum(f.size for f in files)
    assert lib.root.count == len(files)
    for category in (GAMES, SAVES):
        assert lib.total(category) == sum(f.size for f in files if f.category == category)


def test_game_outside_roms_is_counted_with_its_launcher(ports):
    ports.add("roms/wii/Big Game.sh", OUTSIDE.format(root=ports.root, game="big"))
    ports.add("roms/wii/images/Big Game.png")
    ports.add("native/big/disc.rvz", 500_000)
    ports.add("native/big/saves/slot.sav", 9000)
    ports.add("native/common/env.sh")
    worker = ports.read()
    wii = section(worker, "wii")
    assert rows(wii) == ["Big Game", "images/"]
    assert (wii.games, wii.count) == (1, 4)
    assert wii.logical > 509_000
    game = next(f for f in wii.folders if f.launcher)
    assert rows(game) == ["Big Game.sh", "disc.rvz", "saves/"]
    kinds = {f.name: f.category for folder in worker.library.root.walk() for f in folder.files}
    assert (kinds["disc.rvz"], kinds["slot.sav"], kinds["env.sh"]) == (GAMES, SAVES, OTHER)
    counted_once(worker)


def test_launcher_that_passes_on_to_another_section(ports):
    ports.add("roms/xbox/Ring.sh", f'#!/bin/bash\nexec bash "{ports.root}/roms/ports/Ring.sh" "$@"\n')
    ports.add("roms/ports/Ring.sh", BESIDE.format(game="ring"))
    ports.add("roms/ports/ring/maps/a.map", 300_000)
    worker = ports.read()
    xbox, general = section(worker, "xbox"), section(worker, "ports")
    assert rows(xbox) == ["Ring"] and xbox.logical > 300_000
    assert rows(general) == ["Ring.sh"] and general.logical < 1000
    assert (xbox.games, general.games) == (1, 1)
    assert {f.path: s.parent.name for f, s in worker.library.counted_in.items()} == {
        str(ports.root / "roms/ports/Ring.sh"): "xbox"}
    counted_once(worker)


@pytest.mark.parametrize("script", [
    BESIDE, PORTMASTER, 'cd "$(dirname "$0")"\ncd {game}\n', "cd ${{0%/*}}/{game}\n",
    'D=$(dirname "$(readlink -f "$0")")\ncd "$D/{game}"\n'])
def test_ways_of_naming_the_folder(ports, script):
    ports.add("roms/ports/Moth Runner.sh", script.format(game="moth"))
    ports.add("roms/ports/moth/data.bin", 50_000)
    worker = ports.read()
    assert rows(section(worker, "ports")) == ["Moth Runner"]
    counted_once(worker)


def test_folder_shared_by_several_games_stays_put(ports):
    for name in ("One", "Two"):
        ports.add(f"roms/wii/{name}.sh", OUTSIDE.format(root=ports.root, game="engine"))
    ports.add("native/engine/data.bin", 50_000)
    worker = ports.read()
    assert rows(section(worker, "wii")) == ["One.sh", "Two.sh"]
    assert worker.library.total(OTHER) >= 50_000
    counted_once(worker)


@pytest.mark.parametrize("place", ["", "/roms", "/roms/psx", "/saves", "/saves/psx", "/bios",
                                   "/system", "/system/configs", "/nowhere", "/../elsewhere"])
def test_folders_with_another_job_are_never_moved(ports, place):
    for path in ("roms/psx/a.chd", "saves/psx/a.srm", "bios/b.bin", "system/configs/x.cfg"):
        ports.add(path)
    before = ports.read().library.usage
    ports.add("roms/wii/Tool.sh", f'cd "{ports.root}{place}"\n')
    worker = ports.read()
    assert rows(section(worker, "wii")) == ["Tool.sh"]
    after = worker.library.usage
    assert all(before[dev][c] == after[dev][c] for dev in before for c in (SAVES, "bios"))
    counted_once(worker)


def test_a_tool_cannot_take_a_game_from_another_section(ports):
    ports.add("roms/tools/Tidy.sh", f"cd {ports.root}/roms/ports/moth\nrm -f log.txt\n")
    ports.add("roms/ports/moth/data.bin", 50_000)
    worker = ports.read()
    assert rows(section(worker, "tools")) == ["Tidy.sh"]
    assert rows(section(worker, "ports")) == ["moth/"]


def test_links_loops_and_unreadable_scripts_are_harmless(ports):
    target = ports.root.parent / "elsewhere"
    target.mkdir()
    (ports.root / "native").mkdir()
    (ports.root / "native/linked").symlink_to(target)
    ports.add("roms/wii/Linked.sh", OUTSIDE.format(root=ports.root, game="linked"))
    ports.add("roms/wii/A.sh", f"exec {ports.root}/roms/wii/B.sh\n")
    ports.add("roms/wii/B.sh", f"exec {ports.root}/roms/wii/A.sh\n")
    ports.add("roms/wii/Binary.sh", 5000)
    ports.add("roms/wii/Secret.sh").chmod(0)
    worker = ports.read()
    assert (section(worker, "wii").games, worker.error) == (5, "")
    counted_once(worker)


def test_scripts_name_the_usual_path_even_when_another_card_is_read(ports):
    ports.add("roms/wii/Big Game.sh", OUTSIDE.format(root="/userdata", game="big"))
    ports.add("native/big/disc.rvz", 50_000)
    platform = replace(ports.platform, root="/userdata")
    known = systems.load(platform.es_systems)
    found = library.scan(platform, known, str(ports.root))
    launchers.attach(found, known, platform)
    assert [f.title for f in found.systems[0].folders] == ["Big Game"]
