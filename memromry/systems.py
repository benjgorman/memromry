# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""Names and game file types for each system.

The firmware's own es_systems.cfg is the source of truth. The table below only
fills in for desktop use or when that file cannot be read.
"""

from __future__ import annotations

import glob
import os
import xml.etree.ElementTree as ET
from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class System:
    name: str
    types: frozenset[str] = frozenset()   # lower case, no dot; empty means unknown


_BUILTIN = """
3do|3DO|iso chd cue
amiga500|Amiga OCS/ECS|adf uae ipf dms adz lha hdf m3u zip
atari2600|Atari 2600|a26 bin zip 7z
atari7800|Atari 7800|a78 bin zip 7z
c64|Commodore 64|d64 d71 d81 crt prg tap t64 m3u zip 7z
colecovision|ColecoVision|bin col rom zip 7z
dos|DOS|pc dos zip squashfs dosz m3u iso cue
dreamcast|Dreamcast|cdi cue gdi chd m3u
easyrpg|EasyRPG|easyrpg squashfs zip
fbneo|FinalBurn Neo|zip 7z
fds|Famicom Disk System|fds zip 7z
gamegear|Game Gear|bin gg zip 7z
gb|Game Boy|gb zip 7z
gba|Game Boy Advance|gba zip 7z
gbc|Game Boy Color|gbc zip 7z
lynx|Atari Lynx|lnx lyx o zip 7z
mame|MAME|zip 7z
mastersystem|Master System|bin sms zip 7z
megadrive|Mega Drive|bin gen md sg smd zip 7z
n64|Nintendo 64|z64 n64 v64 zip 7z
nds|Nintendo DS|nds bin zip 7z
neogeo|Neo Geo|7z zip
neogeocd|Neo Geo CD|cue iso chd
nes|Nintendo Entertainment System|nes unif unf zip 7z
ngp|Neo Geo Pocket|ngp zip 7z
ngpc|Neo Geo Pocket Color|ngc zip 7z
pcengine|PC Engine|pce bin zip 7z
pcenginecd|PC Engine CD|pce cue ccd iso img chd
pico8|PICO-8|p8 png m3u
ports|Ports|sh squashfs
prboom|PrBoom|wad iwad pwad
psp|PlayStation Portable|iso cso pbp chd
psx|PlayStation|cue img mdf pbp toc cbn m3u ccd chd iso
saturn|Saturn|cue ccd m3u chd iso zip mds
scummvm|ScummVM|scummvm squashfs
sega32x|Sega 32X|32x chd smd bin md zip 7z
segacd|Sega CD|cue iso chd m3u
snes|Super Nintendo|smc fig sfc bsx swc zip 7z
tools|Tools|sh squashfs
virtualboy|Virtual Boy|vb zip 7z
wswan|WonderSwan|ws zip 7z
wswanc|WonderSwan Color|wsc zip 7z
"""


def builtin() -> dict[str, System]:
    rows = (line.split("|") for line in _BUILTIN.strip().splitlines())
    return {key: System(name, frozenset(types.split())) for key, name, types in rows}


def load(paths: Iterable[str]) -> dict[str, System]:
    """Systems keyed by their folder name inside roms/."""
    systems = builtin()
    for path in (match for pattern in paths for match in sorted(glob.glob(pattern))):
        try:
            nodes = ET.parse(path).getroot().iter("system")
        except (OSError, ET.ParseError):
            continue
        for node in nodes:
            folder = os.path.basename((node.findtext("path") or "").rstrip("/"))
            if not folder:
                continue
            types = (node.findtext("extension") or "").lower().replace(".", " ").split()
            systems[folder] = System(node.findtext("fullname") or folder, frozenset(types))
    return systems
