# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
import os
import sys
from dataclasses import replace
from pathlib import Path

import pytest

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
sys.path[:0] = [str(Path(__file__).resolve().parent.parent),
                str(Path(__file__).resolve().parent.parent / "dev")]

from memromry.platforms import KNULLI
from memromry.worker import Worker


class Card:
    """A small user-data folder on disk."""

    def __init__(self, root: Path):
        self.root = root
        (root / "roms").mkdir(parents=True)
        self.platform = replace(KNULLI, root=str(root), boot="", es_systems=(), es_input=(),
                                mounts=str(root / "no-mounts"), fullscreen=False,
                                settings=str(root.parent / "settings.json"))

    def add(self, path: str, data: bytes | str | int = 1000) -> Path:
        """data is the content, or a length to fill with bytes that do not compress."""
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(data, int):
            data = os.urandom(data)
        target.write_bytes(data.encode() if isinstance(data, str) else data)
        return target

    def read(self, **changes) -> Worker:
        return Worker(replace(self.platform, **changes)).run()


@pytest.fixture
def card(tmp_path):
    return Card(tmp_path / "userdata")
