"""Builds one `hn` program that runs without Python installed (a prototype).

    python -m pip install pyinstaller lark regex tzdata
    python packaging/standalone.py

Run it on each system you want a program for: it cannot build for another one."""

import os
import sys
import tempfile
from pathlib import Path

import PyInstaller.__main__

ROOT = Path(__file__).resolve().parent.parent

with tempfile.TemporaryDirectory() as scratch:
    start = Path(scratch) / "hn_start.py"
    start.write_text("from highnative.__main__ import cli\ncli()\n", encoding="utf-8")
    options = [str(start), "--name", "hn", "--onefile", "--console", "--noconfirm", "--clean",
               "--paths", str(ROOT), "--distpath", str(ROOT / "dist"), "--workpath", scratch, "--specpath", scratch,
               # The grammar and icons, and the source that `hn --publish --server` copies.
               "--add-data", f"{ROOT / 'highnative'}{os.pathsep}highnative",
               "--collect-submodules", "highnative", "--collect-data", "lark"]
    if sys.platform == "win32":
        options += ["--collect-data", "tzdata"]     # Windows has no time zone list of its own
    PyInstaller.__main__.run(options)
