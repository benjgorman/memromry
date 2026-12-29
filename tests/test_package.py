# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
import subprocess
import sys
import zipfile
from pathlib import Path

import memromry
import package

ROOT = Path(package.__file__).resolve().parent.parent


def test_release_zip(tmp_path):
    path = package.build(tmp_path)
    assert path.read_bytes() == package.build(tmp_path).read_bytes()
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        archive.extractall(tmp_path / "card")
    assert all(name.startswith("roms/tools/memROMry") for name in names)
    assert [n for n in names if n.endswith(".sh")] == ["roms/tools/memROMry.sh"]
    assert not any("__pycache__" in n or "/dev/" in n or "/tests/" in n for n in names)

    # The unpacked copy must work alone, from its own folder, and leave nothing behind.
    app = tmp_path / "card/roms/tools/memROMry"
    before = sorted(tmp_path.rglob("*"))
    code = "import memromry.app, memromry.ui as u, pygame as p; p.font.init(); print(u.Canvas().width('ok'))"
    result = subprocess.run([sys.executable, "-B", "-c", code], cwd=app, capture_output=True, text=True)
    assert result.returncode == 0 and int(result.stdout.split()[-1]) > 0, result.stderr
    assert sorted(tmp_path.rglob("*")) == before


def test_the_licence_and_the_credit_go_everywhere():
    licence, notice = (ROOT / "LICENSE").read_text(), (ROOT / "NOTICE").read_text()
    assert "GNU GENERAL PUBLIC LICENSE" in licence and "Version 3" in licence
    assert f"memROMry by {memromry.__author__}, {memromry.HOME_PAGE}" in notice
    assert {"roms/tools/memROMry/LICENSE.txt", "roms/tools/memROMry/NOTICE.txt"} <= package.CONTENTS.keys()
    sources = [ROOT / "memROMry.sh", *(path for folder in ("memromry", "dev", "tests")
                                       for path in (ROOT / folder).rglob("*.py"))]
    for path in sources:
        head = path.read_text()[:300]
        assert "Benjamin Gorman" in head and "GPL-3.0-only" in head, path


def test_launcher():
    script = ROOT / "memROMry.sh"
    assert b"\r" not in script.read_bytes()
    assert subprocess.run(["bash", "-n", script]).returncode == 0
