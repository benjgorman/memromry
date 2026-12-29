# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
from dataclasses import replace

import pytest

from memromry.platforms import KNULLI, Probe
from memromry.volumes import Volume, discover, read_mounts

SINGLE = """\
overlay / overlay rw 0 0
tmpfs /media tmpfs rw 0 0
/dev/mmcblk0p1 /boot vfat rw 0 0
/dev/mmcblk0p3 /userdata ext4 rw 0 0
/dev/mmcblk0p1 /media/KNULLI vfat rw 0 0
/dev/mmcblk0p3 /media/SHARE ext4 rw 0 0
"""
DUAL = """\
/dev/mmcblk0p1 /boot vfat rw 0 0
/dev/mmcblk1p1 /var/knullifs fuseblk rw 0 0
/dev/mmcblk1p1 /userdata fuseblk rw 0 0
/dev/mmcblk0p3 /media/SHARE ext4 rw 0 0
/dev/mmcblk1p1 /media/MY\\040GAMES fuseblk rw 0 0
"""


@pytest.fixture
def on(tmp_path):
    def platform(mounts, missing=()):
        path = tmp_path / "mounts"
        path.write_text(mounts)
        table = {point: device for device, point, _ in read_mounts(str(path))}

        def probe(point):
            if point in missing:
                raise OSError(5, "Input/output error")
            holder = max((p for p in table if point.startswith(p)), key=len)
            return Probe(hash(table[holder]), 1000, 600, 300, 512)
        return replace(KNULLI, mounts=str(path), probe=probe)
    return platform


def summary(storage):
    return [(v.card, v.role, v.mount) for v in storage.volumes]


def test_single_card(on):
    assert summary(discover(on(SINGLE))) == [("SD 1", "games", "/userdata"),
                                             ("SD 1", "system", "/boot")]


def test_second_card_mounted_three_times_is_listed_once(on):
    assert summary(discover(on(DUAL))) == [("SD 2", "games", "/userdata"),
                                           ("SD 1", "system", "/boot"),
                                           ("SD 1", "idle", "/media/SHARE")]


def test_looking_at_the_idle_card(on):
    assert summary(discover(on(DUAL), "/media/SHARE"))[:2] == [("SD 1", "idle", "/media/SHARE"),
                                                               ("SD 2", "games", "/userdata")]


def test_roms_on_their_own_partition_are_part_of_the_library(on):
    storage = discover(on(SINGLE + "/dev/sda1 /userdata/roms ext4 rw 0 0\n"))
    assert ("USB", "library", "/userdata/roms") in summary(storage)
    assert storage.skip == set()


def test_bind_mounts_and_runtime_images_inside_the_library_are_skipped(on):
    storage = discover(on(SINGLE + "/dev/mmcblk0p3 /userdata/roms/ports/x/conf ext4 rw 0 0\n"
                          "/dev/loop0 /userdata/system/runtime squashfs ro 0 0\n"))
    assert storage.skip == {"/userdata/roms/ports/x/conf", "/userdata/system/runtime"}
    assert len(storage.volumes) == 2


def test_failed_card_is_shown_as_unavailable(on):
    storage = discover(on(DUAL, missing=["/media/SHARE"]))
    assert [v.error for v in storage.volumes] == ["", "", "Input/output error"]


def test_running_from_memory_is_recognised(on):
    storage = discover(on("/dev/mmcblk0p1 /boot vfat rw 0 0\ntmpfs /userdata tmpfs rw 0 0\n"))
    assert storage.volumes[0].in_memory


def test_escaped_names(tmp_path):
    path = tmp_path / "mounts"
    path.write_text(DUAL)
    assert read_mounts(str(path))[-1][1] == "/media/MY GAMES"
    assert read_mounts(str(tmp_path / "absent")) == []


def test_percentage_ignores_reserved_space():
    assert Volume("", "", "", "", "", total=1000, used=600, free=300).percent == 67
    assert Volume("", "", "", "", "").percent == 0


def test_real_folder_without_a_mount_table(card):
    volume, = discover(card.platform).volumes
    assert volume.total >= volume.used > 0
