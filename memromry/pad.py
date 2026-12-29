# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""Translate controllers and keyboards into a handful of actions.

Buttons are looked up in the frontend's es_input.cfg, which names them by the label
printed on the device. That keeps A as A on every handheld and every external pad.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Iterable, Mapping

UP, DOWN, LEFT, RIGHT = "up", "down", "left", "right"
PAGE_UP, PAGE_DOWN = "page_up", "page_down"
SELECT, BACK, SORT, RESCAN = "select", "back", "sort", "rescan"
START, MENU = "start", "menu"

ACTIONS = {
    "up": UP, "down": DOWN, "left": LEFT, "right": RIGHT, "joystick1up": UP, "joystick1left": LEFT,
    "pageup": PAGE_UP, "pagedown": PAGE_DOWN, "l2": PAGE_UP, "r2": PAGE_DOWN,
    "a": SELECT, "b": BACK, "x": SORT, "y": RESCAN,
    "start": START, "hotkey": MENU,
}
OPPOSITE = {"joystick1up": DOWN, "joystick1left": RIGHT}     # the file names one way per stick axis
AXIS_THRESHOLD = 0.6


def same_model(guid: str) -> str:
    """SDL puts a checksum of the device name in characters 4-8; KNULLI's file has zeros."""
    return guid[:4] + "0000" + guid[8:]


def find_mapping(paths: Iterable[str], guid: str, name: str) -> dict[str, tuple] | None:
    """Same search order as KNULLI: model and name, then model, then name."""
    pads = []
    for path in paths:
        try:
            pads += ET.parse(path).getroot().iter("inputConfig")
        except (OSError, ET.ParseError):
            continue
    guid = same_model(guid)
    for test in (lambda p: same_model(p.get("deviceGUID", "")) == guid and p.get("deviceName") == name,
                 lambda p: same_model(p.get("deviceGUID", "")) == guid,
                 lambda p: p.get("deviceName") == name):
        for node in filter(test, pads):
            try:
                return {i.get("name"): (i.get("type"), int(i.get("id")), int(i.get("value")))
                        for i in node.iter("input")}
            except (TypeError, ValueError):
                continue
    return None


class Pad:
    """Turns raw button, hat and axis events into (action, pressed) pairs."""

    def __init__(self, mapping: Mapping[str, tuple]):
        self.buttons: dict[int, str] = {}
        self.axes: dict[int, list[tuple[int, str]]] = {}
        self.hats: set[int] = set()
        self._held: set[str] = set()
        for name, (kind, number, value) in mapping.items():
            action = ACTIONS.get(name)
            if not action:
                continue
            if kind == "button":
                # The menu key is sometimes also Select; the first meaning wins.
                self.buttons.setdefault(number, action)
            elif kind == "hat":
                self.hats.add(number)
            elif kind == "axis":
                sign = 1 if value > 0 else -1
                self.axes.setdefault(number, []).append((sign, action))
                if name in OPPOSITE:
                    self.axes[number].append((-sign, OPPOSITE[name]))

    def button(self, number: int, pressed: bool) -> list[tuple[str, bool]]:
        action = self.buttons.get(number)
        return [(action, pressed)] if action else []

    def hat(self, number: int, x: int, y: int) -> list[tuple[str, bool]]:
        if number not in self.hats:
            return []
        return self._levels({UP: y > 0, DOWN: y < 0, LEFT: x < 0, RIGHT: x > 0})

    def axis(self, number: int, value: float) -> list[tuple[str, bool]]:
        return self._levels({action: value * sign > AXIS_THRESHOLD
                             for sign, action in self.axes.get(number, ())})

    def _levels(self, levels: dict[str, bool]) -> list[tuple[str, bool]]:
        changed = [(a, on) for a, on in levels.items() if on != (a in self._held)]
        for action, on in changed:
            (self._held.add if on else self._held.discard)(action)
        return changed
