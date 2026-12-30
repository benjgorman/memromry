# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""Run memROMry on a computer, with a pretend card or a real folder.

    python dev/desktop.py                      a full card in slot 2
    python dev/desktop.py --scenario empty     see demo.SCENARIOS for the others
    python dev/desktop.py --size 720x720       the shape of another handheld's screen: see demo.SCREENS
    python dev/desktop.py --root /Volumes/SHARE
"""

import argparse
import os
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import demo

from memromry import app
from memromry.platforms import KNULLI


def main() -> None:
    parser = argparse.ArgumentParser(description="memROMry desktop mode")
    parser.add_argument("--scenario", choices=demo.SCENARIOS, default="dual")
    parser.add_argument("--root", help="a real user-data folder, such as a mounted card")
    parser.add_argument("--size", type=demo.screen, default=(640, 480), metavar="WIDTHxHEIGHT")
    options = parser.parse_args()
    if options.root:
        root = os.path.abspath(options.root)
        platform = replace(KNULLI, root=root, boot="", fullscreen=False, es_input=(), pad={},
                           settings="")             # never write to someone's real card from here
    else:
        platform = demo.build(options.scenario)
    app.run(platform, size=options.size)


if __name__ == "__main__":
    main()
