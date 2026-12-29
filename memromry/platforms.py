# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""Everything that is specific to one firmware lives here.

To support another firmware, add a Platform and teach detect() to recognise it.
Nothing else in the code base should mention a firmware path.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

GAMES, ART, BIOS, SAVES, THEMES, OTHER = CATEGORIES = (
    "games", "art", "bios", "saves", "themes", "other")

CATEGORY_LABELS = {
    GAMES: "Games", ART: "Art & video", BIOS: "BIOS",
    SAVES: "Saves", THEMES: "Themes", OTHER: "Other data",
}


@dataclass(frozen=True)
class Probe:
    """Capacity of one mounted filesystem, in bytes."""
    dev: int
    total: int
    used: int
    free: int
    cluster: int


def probe(path: str) -> Probe:
    vfs = os.statvfs(path)
    unit = vfs.f_frsize or vfs.f_bsize
    return Probe(os.stat(path).st_dev, vfs.f_blocks * unit,
                 (vfs.f_blocks - vfs.f_bfree) * unit, vfs.f_bavail * unit, unit)


@dataclass(frozen=True)
class Platform:
    name: str
    root: str                                    # the user-data folder
    roms: str = "roms"                           # relative to root
    folders: Mapping[str, str] = field(default_factory=dict)  # relative path -> category
    boot: str = ""                               # a mount point on the system card
    mounts: str = "/proc/self/mounts"
    es_systems: tuple[str, ...] = ()             # may use *; later files override earlier ones
    es_input: tuple[str, ...] = ()               # first match wins
    recovery: str = ""                           # recent play history, relative to root
    since: int = 1980                            # no play date can be older than this year
    settings: str = ""                           # memROMry's own choices; empty: not saved
    pad: Mapping[str, tuple] = field(default_factory=dict)    # fallback button map
    fallback_fonts: tuple[str, ...] = ()         # for scripts the bundled font lacks
    fullscreen: bool = True
    probe: Callable[[str], Probe] = probe
    trust_blocks: bool = True                    # False: estimate disk use from clusters


# Relative to the user-data folder. Anything not listed counts as "Other data".
BATOCERA_FOLDERS = {
    "bios": BIOS,
    "saves": SAVES,
    "screenshots": ART,
    "recordings": ART,
    "themes": THEMES,
    "theme-customizations": THEMES,
    "decorations": THEMES,
    "splash": THEMES,
    "system/configs/emulationstation/themes": THEMES,
}

# "Anbernic RG35XX-H Controller" in KNULLI 20260511's es_input.cfg.
# Only used if that file cannot be read. Values are (type, id, value).
H700_PAD = {
    "a": ("button", 3, 1), "b": ("button", 4, 1),
    "y": ("button", 5, 1), "x": ("button", 6, 1),
    "pageup": ("button", 7, 1), "pagedown": ("button", 8, 1),
    "l2": ("button", 13, 1), "r2": ("button", 14, 1),
    "start": ("button", 10, 1), "hotkey": ("button", 11, 1),
    "up": ("hat", 0, 1), "right": ("hat", 0, 2),
    "down": ("hat", 0, 4), "left": ("hat", 0, 8),
    "joystick1left": ("axis", 0, -1), "joystick1up": ("axis", 1, -1),
}

KNULLI = Platform(
    name="KNULLI",
    root="/userdata",
    folders=BATOCERA_FOLDERS,
    boot="/boot",
    es_systems=("/usr/share/emulationstation/es_systems.cfg",
                "/userdata/system/configs/emulationstation/es_systems.cfg",
                "/userdata/system/configs/emulationstation/es_systems_*.cfg"),
    es_input=("/userdata/system/configs/emulationstation/es_input.cfg",
              "/usr/share/emulationstation/es_input.cfg"),
    recovery="system/configs/emulationstation/recovery",
    since=2024,                                  # when KNULLI and the RG35XX H both appeared
    settings="/userdata/system/configs/memromry/settings.json",
    pad=H700_PAD,
    fallback_fonts=("/usr/share/emulationstation/resources/DroidSansFallbackFull.ttf",),
)


def detect() -> Platform | None:
    if os.path.isdir("/usr/share/knulli"):
        return KNULLI
    return None
