"""Builds High Native as a folder with its own Python inside: dist/hn/hn.

    python -m pip install pyinstaller lark regex tzdata
    python packaging/standalone.py             builds dist/hn/
    python packaging/standalone.py --release   also packs it into website/releases/

Run it on each system you want a program for: it cannot build for another one. A Linux build runs on
systems as old as the Python used to build it allows, so use a portable one (such as uv's)."""

import os
import platform
import shutil
import sys
import sysconfig
import tarfile
import tempfile
from pathlib import Path

import PyInstaller.__main__

ROOT = Path(__file__).resolve().parent.parent
# Parts of Python's own library that are large, or only for building Python itself.
LEFT_OUT = {"antigravity", "ensurepip", "idlelib", "lib2to3", "this", "tkinter", "turtle", "turtledemo", "venv"}


def build():
    with tempfile.TemporaryDirectory() as scratch:
        start = Path(scratch) / "hn_start.py"
        start.write_text("from highnative.__main__ import cli\ncli()\n", encoding="utf-8")
        package = Path(scratch) / "highnative"
        shutil.copytree(ROOT / "highnative", package, ignore=shutil.ignore_patterns("__pycache__"))
        options = [str(start), "--name", "hn", "--onedir", "--console", "--noconfirm", "--clean",
                   "--paths", str(ROOT), "--distpath", str(ROOT / "dist"), "--workpath", scratch,
                   "--specpath", scratch,
                   # The grammar and icons, and the source that `hn --publish --server` copies.
                   "--add-data", f"{package}{os.pathsep}highnative",
                   "--collect-submodules", "highnative", "--collect-data", "lark"]
        # So use_python finds Python's own library, not only what High Native happens to import.
        for name in sorted(sys.stdlib_module_names):
            if not name.startswith("_") and name not in LEFT_OUT:
                options += ["--hidden-import", name]
        if sys.platform == "win32":
            options += ["--collect-data", "tzdata"]     # Windows has no time zone list of its own
        PyInstaller.__main__.run(options)
    return ROOT / "dist" / "hn"


def pack(folder):
    """One .tar.gz holding the folder as hn/, for install.sh."""
    sys.path.insert(0, str(ROOT))
    from highnative import __version__
    system = {"win32": "windows", "darwin": "macos"}.get(sys.platform, "linux")
    target = ROOT / "website" / "releases" / f"highnative-{__version__}-{system}-{platform.machine().lower()}.tar.gz"
    target.parent.mkdir(exist_ok=True)
    shutil.copy(ROOT / "LICENSE", folder / "LICENSE")
    python_license = Path(sysconfig.get_path("stdlib")) / "LICENSE.txt"
    if python_license.is_file():
        shutil.copy(python_license, folder / "PYTHON_LICENSE.txt")
    with tarfile.open(target, "w:gz") as archive:
        archive.add(folder, arcname="hn")
    return target


if __name__ == "__main__":
    made = build()
    if "--release" in sys.argv:
        print(pack(made))
