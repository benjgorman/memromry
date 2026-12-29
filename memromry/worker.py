# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""Runs the analysis on a background thread so the interface never waits for the card."""

from __future__ import annotations

import os
import sys
import threading
import traceback

from . import games, health, launchers, library, memories, systems, volumes
from .platforms import Platform


class Worker:
    """One rescan. The interface polls these attributes and only ever sets progress.cancelled."""

    def __init__(self, platform: Platform, root: str | None = None):
        self.platform = platform
        self.root = root or platform.root
        self.progress = library.Progress()
        self.storage: volumes.Storage | None = None
        self.library: library.Library | None = None
        self.issues: list[health.Issue] | None = None
        self.games: list[memories.Game] = []
        self.systems: dict[str, systems.System] = {}
        self.error = ""
        self.done = False
        self._thread = threading.Thread(target=self._guard, daemon=True)

    def start(self) -> Worker:
        self._thread.start()
        return self

    def cancel(self, wait: bool = False) -> None:
        self.progress.cancelled = True
        if wait and self._thread.is_alive():
            self._thread.join(2)

    def _guard(self) -> None:
        if sys.platform == "linux":
            try:                             # let the interface win when both want the CPU
                os.setpriority(os.PRIO_PROCESS, threading.get_native_id(), 10)
            except OSError:
                pass
        try:
            self.run()
        except library.Cancelled:
            pass
        except OSError as error:
            self.error = error.strerror or str(error)
        except Exception:
            traceback.print_exc()
            self.error = "Something went wrong while reading the card"
        self.done = True

    def run(self) -> Worker:
        self.storage = volumes.discover(self.platform, self.root)
        if self.platform.boot and self.storage.volumes[0].in_memory:
            # What KNULLI does when no card can be mounted. Everything in it is temporary.
            self.error = f"{self.platform.name} could not mount a card and is running from memory"
            return self
        self.systems = systems.load(self.platform.es_systems)
        clusters = {v.dev: v.cluster for v in self.storage.volumes if not v.error}
        found = library.scan(self.platform, self.systems, self.root, self.storage.skip,
                             clusters, self.progress)
        launchers.attach(found, self.systems, self.platform)
        for folder in found.systems:
            self.progress.check()
            games.group(folder, self.systems.get(folder.name))
        self.games = memories.collect(found, self.platform)
        self.library = found                 # usable from here on; health results follow
        self.issues = health.check(found, self.systems, self.progress)
        return self
