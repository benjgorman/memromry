import subprocess
import sys
import zipfile
from pathlib import Path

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


def test_launcher():
    script = ROOT / "memROMry.sh"
    assert b"\r" not in script.read_bytes()
    assert subprocess.run(["bash", "-n", script]).returncode == 0
