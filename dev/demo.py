# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""Builds a pretend KNULLI card so the interface can be tried without a handheld.

Big files are sparse: they report a realistic length but take almost no real space.
Every name is invented or generic, and no file contains any game data.
"""

from __future__ import annotations

import os
import random
import shutil
import struct
import sys
import tempfile
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from memromry import health
from memromry.platforms import KNULLI, Platform, Probe

KB, MB, GB = 1000, 1000 ** 2, 1000 ** 3
CLUSTER = 128 * 1024                    # what KNULLI's exFAT cards use
MARKER = ".memromry-demo"
SCENARIOS = ("dual", "single", "full", "empty", "missing", "blank")
SCREENS = {                     # the screens we lay things out for, and who has them
    "640x480": "RG28XX, RG35XX and RG40XX families", "720x480": "RG34XX and RG34XX SP", "720x720": "RG CubeXX",
    "1024x768": "TrimUI Brick", "1280x720": "TrimUI Smart Pro and Smart Pro S",
}

FIRST = ("Amber Azure Brass Cobalt Copper Crimson Crystal Ember Gilded Hollow Iron Ivory Jade "
         "Lunar Mystic Neon Obsidian Phantom Pixel Rogue Rusty Scarlet Silent Silver Solar "
         "Starlit Thunder Turbo Velvet Wandering").split()
SECOND = ("Arena Armada Bastion Brigade Caverns Circuit Citadel Corsair Drifter Dungeon Express "
          "Falcon Frontier Garden Harbour Knights Labyrinth Lagoon Legend Monarch Odyssey Outpost "
          "Quest Racer Raiders Saga Sentinel Skies Tactics Voyage").split()
REGIONS = ("(USA)", "(Europe)", "(Japan)", "(World)", "(USA, Europe)")

CARTRIDGES = {                          # folder: (count, type, smallest, largest)
    "nes": (96, "nes", 40 * KB, 512 * KB), "snes": (118, "sfc", 512 * KB, 4 * MB),
    "gb": (74, "gb", 32 * KB, 1 * MB), "gbc": (66, "gbc", 512 * KB, 4 * MB),
    "gba": (142, "gba", 4 * MB, 32 * MB), "megadrive": (88, "md", 512 * KB, 4 * MB),
    "mastersystem": (31, "sms", 128 * KB, 512 * KB), "gamegear": (24, "gg", 128 * KB, 1 * MB),
    "n64": (22, "z64", 8 * MB, 64 * MB), "nds": (38, "nds", 32 * MB, 256 * MB),
    "pcengine": (19, "pce", 256 * KB, 1 * MB), "fbneo": (164, "7z", 200 * KB, 30 * MB),
}


class Builder:
    def __init__(self, root: Path):
        self.root = root
        self.random = random.Random(35)
        self.used: set[str] = set()

    def title(self) -> str:
        while True:
            name = f"{self.random.choice(FIRST)} {self.random.choice(SECOND)}"
            if self.random.random() < 0.3:
                name += f" {self.random.choice(('II', 'III', 'DX', '64', 'Zero'))}"
            if name not in self.used:
                self.used.add(name)
                return name

    def file(self, path: str, size: int = 0, head: bytes = b"") -> Path:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "wb") as handle:
            handle.write(head)
            handle.truncate(max(size, len(head)))
        return target

    def text(self, path: str, content: str) -> None:
        self.file(path, head=content.encode())

    def disc(self, path: str, size: int, share: float) -> None:
        """A disc image; share is how much of it is incompressible."""
        size -= size % 2352
        target = self.file(path, size)
        with open(target, "r+b") as handle:
            for offset in health.sample_offsets(size):
                handle.seek(offset)
                handle.write(self.random.randbytes(int(health.SAMPLE_SIZE * share)))

    def cue(self, folder: str, name: str, size: int, share: float = 0.6) -> None:
        self.disc(f"{folder}/{name}.bin", size, share)
        self.text(f"{folder}/{name}.cue",
                  f'FILE "{name}.bin" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n')

    def chd(self, path: str, size: int, cut_short: bool = False) -> None:
        index = size + 5 * MB if cut_short else size - 4096
        self.file(path, size, struct.pack(">8sII16xQQQ", b"MComprHD", 124, 5, size * 2, index, 0))

    def iso(self, path: str, size: int, share: float = 0.7) -> None:
        self.disc(path, size, share)
        size = (self.root / path).stat().st_size
        with open(self.root / path, "r+b") as handle:
            volume = bytearray(2048)
            volume[:6] = b"\x01CD001"
            struct.pack_into("<I", volume, 80, size // 2048)
            struct.pack_into("<H", volume, 128, 2048)
            handle.seek(16 * 2048)
            handle.write(volume)

    def media(self, system: str, names: list[str]) -> None:
        for name in names:
            self.file(f"roms/{system}/images/{name}-image.png", self.random.randint(90, 420) * KB)
            if self.random.random() < 0.55:
                self.file(f"roms/{system}/videos/{name}-video.mp4", self.random.randint(1, 6) * MB)

    def history(self) -> None:
        """What EmulationStation would have recorded: some ratings, some play history, gaps."""
        rnd, latest = random.Random(8), datetime(2026, 12, 28, 20, 15)
        for system in sorted((self.root / "roms").iterdir()):
            nodes = []
            for path in sorted(system.iterdir()):
                kind = path.suffix[1:]
                if kind not in ("chd", "cue", "m3u", "iso", "sh", *(c[1] for c in CARTRIDGES.values())):
                    continue
                details = f"<path>./{path.name}</path><name>{path.stem.split(' (')[0]}</name>"
                if rnd.random() < 0.8:
                    details += f"<rating>{min(0.95, max(0.2, round(rnd.gauss(0.68, 0.2), 2)))}</rating>"
                if rnd.random() < 0.45:
                    plays, days = rnd.choice((1, 1, 1, 2, 2, 3, 4, 9, 14)), int(rnd.random() ** 1.5 * 800)
                    details += (f"<playcount>{plays}</playcount><gametime>{plays * rnd.randint(90, 2600)}</gametime>"
                                f"<lastplayed>{latest - timedelta(days=days):%Y%m%dT%H%M%S}</lastplayed>")
                    if rnd.random() < 0.5:
                        self.file(f"saves/{system.name}/{path.stem}.srm", rnd.choice((8, 32, 128)) * KB)
                        self.file(f"saves/{system.name}/{path.stem}.state1", rnd.randint(300, 4200) * KB)
                if rnd.random() < 0.05:
                    details += "<favorite>true</favorite>"
                nodes.append(f"<game>{details}</game>")
            if nodes:
                self.text(f"roms/{system.name}/gamelist.xml", f"<gameList>{''.join(nodes)}</gameList>")

    def frame(self) -> None:
        """The folders KNULLI creates on a new card."""
        for system in (*CARTRIDGES, "psx", "psp", "dreamcast", "segacd", "ports", "tools",
                       "atari2600", "lynx", "saturn", "c64", "amiga500", "virtualboy", "3do"):
            self.text(f"roms/{system}/_info.txt", "Put your files here.")
        for name in ("bios", "saves", "themes", "screenshots", "system/configs", "music"):
            (self.root / name).mkdir(parents=True, exist_ok=True)

    def games(self) -> None:
        rnd = self.random
        for system, (count, kind, low, high) in CARTRIDGES.items():
            names = [f"{self.title()} {rnd.choice(REGIONS)}" for _ in range(count)]
            for name in names:
                size = int(low * (high / low) ** rnd.random())
                head = b"7z\xbc\xaf\x27\x1c" + bytes(6) + struct.pack("<QQ", size - 132, 100)
                self.file(f"roms/{system}/{name}.{kind}", size, head if kind == "7z" else b"")
            self.media(system, names)

        psx = [f"{self.title()} {rnd.choice(REGIONS)}" for _ in range(34)]
        for name in psx[:22]:
            self.chd(f"roms/psx/{name}.chd", rnd.randint(140, 480) * MB)
        for name in psx[22:]:
            self.cue("roms/psx", name, rnd.randint(280, 690) * MB, rnd.uniform(0.45, 0.8))
        long_name = "Wandering Citadel - The Long Road to the Northern Harbour (USA)"
        for number in range(1, 4):
            self.chd(f"roms/psx/{long_name} (Disc {number}).chd", rnd.randint(320, 440) * MB)
        self.text(f"roms/psx/{long_name}.m3u",
                  "".join(f"{long_name} (Disc {n}).chd\n" for n in range(1, 4)))
        for number in (1, 2):
            self.chd(f"roms/psx/Velvet Odyssey (Europe) (Disc {number}).chd", 410 * MB)
        self.media("psx", psx)

        psp = [f"{self.title()} {rnd.choice(REGIONS)}" for _ in range(17)]
        for name in psp[:9]:
            self.iso(f"roms/psp/{name}.iso", rnd.randint(300, 1700) * MB, rnd.uniform(0.6, 0.97))
        for name in psp[9:]:
            self.chd(f"roms/psp/{name}.chd", rnd.randint(180, 1100) * MB)
        self.media("psp", psp)

        dreamcast = [f"{self.title()} {rnd.choice(REGIONS)}" for _ in range(9)]
        for name in dreamcast:
            self.chd(f"roms/dreamcast/{name}.chd", rnd.randint(350, 1100) * MB)
        self.media("dreamcast", dreamcast)
        for _ in range(6):
            self.cue("roms/segacd", f"{self.title()} (USA)", rnd.randint(180, 480) * MB, 0.75)

        for name in ("Lantern Keep", "Moth Runner", "Tin Orchard"):
            self.text(f"roms/ports/{name}.sh", "#!/bin/bash\n"
                      f"GAMEDIR=/$directory/ports/{name.replace(' ', '').lower()}\ncd $GAMEDIR\n")
            for part in range(rnd.randint(8, 30)):
                self.file(f"roms/ports/{name.replace(' ', '').lower()}/data/pack{part:02}.dat",
                          rnd.randint(2, 40) * MB)

    def faults(self) -> None:
        self.file("roms/gba/Hollow Lagoon (Europe).gba")
        self.file("roms/snes/Rusty Express (Japan).sfc")
        self.chd("roms/psx/Copper Skies (USA).chd", 96 * MB, cut_short=True)
        self.file("roms/nds/Neon Harbour (USA).nds.filepart", 41 * MB)
        self.text("roms/psx/Silent Frontier (USA).cue",
                  'FILE "Silent Frontier (USA).bin" BINARY\n  TRACK 01 MODE2/2352\n')
        self.text("roms/psx/Obsidian Saga (USA).m3u",
                  "Obsidian Saga (USA) (Disc 1).chd\nObsidian Saga (USA) (Disc 2).chd\n")
        self.chd("roms/psx/Obsidian Saga (USA) (Disc 1).chd", 388 * MB)

    def everything_else(self) -> None:
        rnd = self.random
        for name, size in (("scph5501.bin", 512 * KB), ("gba_bios.bin", 16 * KB),
                           ("dc/dc_boot.bin", 2 * MB), ("neogeo.zip", 1800 * KB),
                           ("PPSSPP/flash0/font.pgf", 9 * MB)):
            self.file(f"bios/{name}", size)
        for theme in ("mint-condition", "arcade-night"):
            for part in range(70):
                self.file(f"themes/{theme}/art/{part:03}.png", rnd.randint(200, 3900) * KB)
        for shot in range(24):
            self.file(f"screenshots/shot-{shot:03}.png", rnd.randint(60, 300) * KB)
        for track in range(14):
            self.file(f"music/track {track + 1:02}.ogg", rnd.randint(3, 9) * MB)
        self.file("system/logs/es_launch_stdout.log", 240 * KB)
        self.file("system/.local/share/PortMaster/libs/runtime.squashfs", 210 * MB)


def screen(size: str) -> tuple[int, int]:
    """640x480 as two numbers."""
    wide, tall = size.lower().split("x")
    return int(wide), int(tall)


def build(scenario: str = "dual", where: str | None = None) -> Platform:
    """Create the pretend card, replacing the last one, and describe it as a platform."""
    base = Path(where or tempfile.gettempdir()) / f"memromry-demo-{scenario}"
    if base.exists():
        if not (base / MARKER).exists():
            raise SystemExit(f"{base} was not made by memROMry, so it has been left alone")
        shutil.rmtree(base)
    card, spare, boot = base / "userdata", base / "media" / "SHARE", base / "boot"
    boot.mkdir(parents=True)
    (base / MARKER).touch()

    builder = Builder(card)
    if scenario != "missing":
        builder.frame()
    if scenario in ("dual", "single", "full"):
        builder.games()
        builder.faults()
        builder.history()
        builder.everything_else()
    if scenario == "blank":
        shutil.rmtree(card)
        card.mkdir()

    rows = [("/dev/mmcblk0p1", boot, "vfat")]
    if scenario == "dual":
        old = Builder(spare)
        old.frame()
        for name in ("Amber Racer (USA)", "Jade Knights (Europe)", "Solar Quest (World)"):
            old.file(f"roms/gba/{name}.gba", 16 * MB)
        # KNULLI mounts the second card more than once; it must only be listed once.
        rows += [("/dev/mmcblk1p1", base / "knullifs", "exfat"), ("/dev/mmcblk1p1", card, "exfat"),
                 ("/dev/mmcblk1p1", base / "media" / "GAMES", "exfat"),
                 ("/dev/mmcblk0p3", spare, "ext4")]
    elif scenario != "missing":
        rows.append(("/dev/mmcblk0p3", card, "ext4"))
    mounts = base / "mounts"
    mounts.write_text("".join(f"{d} {str(p).replace(' ', chr(92) + '040')} {t} rw 0 0\n"
                              for d, p, t in rows))

    def used(path: Path) -> int:
        return sum(-(-os.path.getsize(os.path.join(folder, name)) // CLUSTER) * CLUSTER
                   for folder, _, names in os.walk(path) for name in names)

    filled = used(card) + 90 * MB
    whole = {"dual": 128 * GB, "full": int(filled * 1.03)}.get(scenario, 64 * GB)
    sizes = {str(card): (whole, filled),
             str(spare): (24 * GB, used(spare) + 60 * MB), str(boot): (8 * GB, 3_400 * MB)}

    def probe(path: str) -> Probe:
        real = os.stat(path).st_dev
        total, taken = sizes[path]
        # Everything really lives on one disk, so invent numbers for the other volumes.
        dev = real if path == str(card) else -1 - list(sizes).index(path)
        return Probe(dev, total, taken, total - taken, CLUSTER)

    return replace(KNULLI, root=str(card), boot=str(boot), mounts=str(mounts), es_systems=(),
                   es_input=(), pad={}, fullscreen=False, trust_blocks=False, probe=probe,
                   settings=str(base / "settings.json"))
