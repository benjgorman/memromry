# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""Find the storage volumes that matter and work out which card each one is on."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass

from .platforms import Platform

DISK_FS = {"ext2", "ext3", "ext4", "vfat", "msdos", "exfat", "fuseblk", "fuse.exfat",
           "ntfs", "ntfs3", "btrfs", "f2fs", "xfs", "hfsplus"}
SHARED_FS = {"nfs", "nfs4", "cifs", "smb3", "fuse.mergerfs"}
RAM_FS = {"tmpfs", "ramfs"}
VIRTUAL_DEVICES = re.compile(r"^/dev/(loop|ram|zram|dm-)")


@dataclass
class Volume:
    mount: str
    device: str
    fstype: str
    card: str                # "SD 1", "SD 2", "USB", "Network" or "Storage"
    role: str                # "games", "library", "system" or "idle"; see _role
    dev: int = 0
    total: int = 0
    used: int = 0
    free: int = 0
    cluster: int = 4096
    error: str = ""

    @property
    def percent(self) -> int:
        """Like df: space reserved by the filesystem is not counted as available."""
        usable = self.used + self.free
        return round(100 * self.used / usable) if usable else 0

    @property
    def in_memory(self) -> bool:
        return self.fstype in RAM_FS

    @property
    def filesystem(self) -> str:
        names = {"vfat": "FAT32", "exfat": "exFAT", "fuse.exfat": "exFAT",
                 "ntfs": "NTFS", "ntfs3": "NTFS", "fuse.mergerfs": "merged"}
        if self.fstype == "fuseblk":
            return "exFAT/NTFS"          # the kernel reports both the same way
        return names.get(self.fstype, self.fstype)


@dataclass
class Storage:
    volumes: list[Volume]    # the one being looked at comes first
    skip: set[str]           # mount points inside the library that must not be entered


def read_mounts(path: str) -> list[tuple[str, str, str]]:
    """(device, mount point, filesystem) for every mount, oldest first."""
    try:
        with open(path, encoding="utf-8", errors="surrogateescape") as handle:
            rows = [line.split() for line in handle]
    except OSError:
        return []

    def plain(text: str) -> str:
        return re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), text)

    return [(plain(r[0]), plain(r[1]), r[2]) for r in rows if len(r) >= 3]


def _disk(device: str) -> str:
    """/dev/mmcblk1p3 -> mmcblk1, /dev/sda1 -> sda."""
    name = os.path.basename(device)
    match = re.match(r"((?:mmcblk|nvme\d+n)\d+)(?:p\d+)?$", name)
    return match[1] if match else name.rstrip("0123456789")


def _within(path: str, parent: str) -> bool:
    return path == parent or path.startswith(parent.rstrip("/") + "/")


def discover(platform: Platform, root: str | None = None) -> Storage:
    root = root or platform.root
    # A later mount hides an earlier one at the same place.
    mounts = {point: (device, fstype)
              for device, point, fstype in read_mounts(platform.mounts)}
    system_disk = _disk(mounts[platform.boot][0]) if platform.boot in mounts else ""

    def holder(path: str) -> str | None:
        return max((p for p in mounts if _within(path, p)), key=len, default=None)

    home, active = holder(root), holder(platform.root)
    real = [p for p, (device, fstype) in mounts.items()
            if fstype in SHARED_FS
            or (fstype in DISK_FS and device.startswith("/dev/")
                and not VIRTUAL_DEVICES.match(device))]
    if home is None:
        home, mounts = root, {**mounts, root: ("", "")}
    # The card being looked at, the one in use, anything mounted inside it, then the rest.
    # One card is often mounted in several places; whichever comes first here is kept.
    order = [home] + sorted((p for p in real if p != home),
                            key=lambda p: (p != active, not _within(p, platform.root),
                                           p != platform.boot, p))

    volumes: list[Volume] = []
    devices: set[str] = set()
    ids: set[int] = set()
    for point in order:
        device, fstype = mounts[point]
        if device.startswith("/dev/"):
            device = os.path.realpath(device)
            if device in devices:
                continue
            devices.add(device)
        volume = Volume(point, device, fstype, _card(device, fstype, system_disk),
                        _role(point, active or home, platform))
        try:
            info = platform.probe(root if point == home else point)
        except OSError as error:
            volume.error = error.strerror or "Unavailable"
        else:
            if info.dev in ids:
                continue
            ids.add(info.dev)
            volume.dev, volume.total, volume.used = info.dev, info.total, info.used
            volume.free, volume.cluster = info.free, info.cluster
        volumes.append(volume)

    kept = {v.mount for v in volumes}
    skip = {p for p in mounts if p != root and _within(p, root) and p not in kept}
    return Storage(volumes, skip)


def _card(device: str, fstype: str, system_disk: str) -> str:
    if fstype in SHARED_FS:
        return "Merged" if fstype == "fuse.mergerfs" else "Network"
    disk = _disk(device)
    if disk.startswith("mmcblk"):
        return "SD 1" if not system_disk or disk == system_disk else "SD 2"
    return "USB" if disk.startswith("sd") else "Storage"


def _role(point: str, active: str, platform: Platform) -> str:
    if point == active:
        return "games"           # the card the firmware is using
    if _within(point, platform.root):
        return "library"         # another volume mounted inside it
    return "system" if point == platform.boot else "idle"
