# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""Build the zip for a GitHub release:  python dev/package.py"""

import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from memromry import __version__

# Unzipped at the top of the card, everything lands in KNULLI's Tools menu.
# There must be only one .sh file: every one of them becomes a menu entry.
CONTENTS = {
    "roms/tools/memROMry.sh": ROOT / "memROMry.sh",
    # For the menu: box art, a screenshot and a logo, because themes differ in which they show.
    "roms/tools/images/memROMry-thumb.png": ROOT / "images/memROMry-thumb.png",
    "roms/tools/images/memROMry-image.png": ROOT / "docs/screenshots/overview.png",
    "roms/tools/images/memROMry-marquee.png": ROOT / "images/memROMry-marquee.png",
    "roms/tools/memROMry/LICENSE.txt": ROOT / "LICENSE",
    "roms/tools/memROMry/NOTICE.txt": ROOT / "NOTICE",
    **{f"roms/tools/memROMry/{path.relative_to(ROOT).as_posix()}": path
       for path in sorted((ROOT / "memromry").rglob("*"))
       if path.suffix in (".py", ".ttf", ".txt", ".png", ".json")},
}


def build(folder: Path = ROOT / "dist") -> Path:
    folder.mkdir(exist_ok=True)
    target = folder / f"memROMry-{__version__}-knulli.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, source in CONTENTS.items():
            # A fixed date makes the same source always produce the same zip.
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o755 if name.endswith(".sh") else 0o644) << 16
            archive.writestr(info, source.read_bytes())
    return target


if __name__ == "__main__":
    path = build()
    print(f"{path.relative_to(ROOT)}  {path.stat().st_size:,} bytes")
