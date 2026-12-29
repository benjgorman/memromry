# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
import sys

from . import __version__, app, platforms


def main() -> int:
    platform = platforms.detect()
    if not platform:
        print("memROMry runs on KNULLI. On a computer, use: python dev/desktop.py", file=sys.stderr)
        return 2
    print(f"memROMry {__version__} on {platform.name}")
    app.run(platform)
    return 0


if __name__ == "__main__":
    sys.exit(main())
