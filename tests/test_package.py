# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import memromry
import package
import pytest

ROOT = Path(package.__file__).resolve().parent.parent


def test_release_zip(tmp_path):
    path = package.build(tmp_path)
    assert path.read_bytes() == package.build(tmp_path).read_bytes()
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        archive.extractall(tmp_path / "card")
    assert all(name.startswith(("roms/tools/memROMry", "roms/tools/images/memROMry-")) for name in names)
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
    addresses = set(re.findall(r"https?://[^/\s\"]+", script.read_text()))
    assert addresses == {"http://127.0.0.1:1234"}               # only ever the handheld itself


@pytest.mark.parametrize("known, sent", [
    ('{"name": "memROMry"}', ["thumbnail", "image", "marquee"]),
    ('{"image": "/chosen/by/someone"}', ["thumbnail", "marquee"]),
    ('{"thumbnail": "a", "image": "b", "marquee": "c"}', []),
    (None, [])])                                                # no menu running
def test_the_launcher_adds_only_missing_pictures(tmp_path, known, sent):
    """Runs the real script with a pretend curl and python3 that write down what they were asked."""
    tools, bin_ = tmp_path / "a folder" / "tools", tmp_path / "bin"
    (tools / "memROMry").mkdir(parents=True)
    bin_.mkdir()
    (tools / "memROMry.sh").write_bytes((ROOT / "memROMry.sh").read_bytes())
    reply = "exit 7" if known is None else f"printf %s '{known}'"
    commands = {
        "curl": f'[[ "$*" == *--data-binary* ]] && echo "$*" >> {tmp_path}/sent || {{ {reply}; }}',
        "md5sum": 'cat > /dev/null; echo "0123456789abcdef0123456789abcdef  -"',
        "python3": f'sleep 0.5; echo "$PWD $*" > {tmp_path}/started'}
    for name, body in commands.items():
        (bin_ / name).write_text(f"#!/bin/bash\n{body}\n")
        (bin_ / name).chmod(0o755)
    subprocess.run(["bash", tools / "memROMry.sh"], check=True, cwd="/",
                   env={"PATH": f"{bin_}:/usr/bin:/bin"})
    assert (tmp_path / "started").read_text().endswith("tools/memROMry -B -m memromry\n")
    asked = (tmp_path / "sent").read_text().splitlines() if (tmp_path / "sent").exists() else []
    entry = "http://127.0.0.1:1234/systems/tools/games/0123456789abcdef0123456789abcdef/media/"
    assert [line.split()[-1] for line in asked] == [entry + field for field in sent]
    names = set(re.findall(r"@(\S+)", " ".join(asked)))
    assert {f"roms/tools/{name}" for name in names} <= package.CONTENTS.keys()
