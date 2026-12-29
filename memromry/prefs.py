# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""The few things memROMry remembers: options, protected games and dismissed suggestions.

This is the only module allowed to write, and it writes one small file of its own, only when
the person using it changes something. If that fails, choices last until memROMry closes.
"""

from __future__ import annotations

import json
import os


class Prefs:
    def __init__(self, path: str = ""):
        self.path = path
        self.calm = False                       # reduced motion
        self.chatty = True                      # show ROM's comments
        self.protected: dict[str, str] = {}     # game key -> name
        self.dismissed: dict[str, str] = {}
        self.saved = True
        try:
            with open(path, "rb") as handle:
                data = json.load(handle)
            self.calm = data.get("reduced_motion") is True
            self.chatty = data.get("comments") is not False
            self.protected = _names(data.get("protected"))
            self.dismissed = _names(data.get("dismissed"))
        except (OSError, ValueError, AttributeError):
            pass                                # missing or damaged: start again

    def flip(self, names: dict[str, str], key: str, name: str) -> bool:
        """Add a game to one of the lists, or take it off. Returns whether it is now listed."""
        if names.pop(key, None) is None:
            names[key] = name
        self.save()
        return key in names

    def save(self) -> None:
        self.saved = False
        if not self.path:
            return
        data = {"reduced_motion": self.calm, "comments": self.chatty,
                "protected": self.protected, "dismissed": self.dismissed}
        draft = self.path + ".new"
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(draft, "w", encoding="utf-8", errors="replace") as handle:
                json.dump(data, handle, indent=1, ensure_ascii=False)
            os.replace(draft, self.path)        # never leaves a half-written file behind
            self.saved = True
        except OSError:
            pass


def _names(data: object) -> dict[str, str]:
    return {str(k): str(v) for k, v in data.items()} if isinstance(data, dict) else {}
