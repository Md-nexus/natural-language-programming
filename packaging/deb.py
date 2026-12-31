"""Makes a .deb for 64-bit Debian and Ubuntu from dist/hn, in website/releases/.

    python packaging/standalone.py
    python packaging/deb.py

The program goes in /opt/high-native, owned by root, with /usr/bin/hn pointing at it."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from highnative import __version__, desktop  # noqa: E402

PROGRAM = "/opt/high-native/hn"


def build():
    with tempfile.TemporaryDirectory() as scratch:
        tree = Path(scratch) / "tree"
        shutil.copytree(ROOT / "dist" / "hn", tree / "opt" / "high-native", symlinks=True)
        (tree / "usr" / "bin").mkdir(parents=True)
        (tree / "usr" / "bin" / "hn").symlink_to(PROGRAM)

        # The same menu entries, file type and icons that `hn --setup` writes, but for every user.
        os.environ["XDG_DATA_HOME"] = str(tree / "usr" / "share")
        desktop._start = lambda: [PROGRAM]
        desktop._quietly = lambda *command: None     # the package system refreshes its own lists
        desktop.shutil.which = lambda name: None     # don't copy icons for this computer's theme
        desktop._linux(remove=False)

        notes = tree / "usr" / "share" / "doc" / "highnative"
        notes.mkdir(parents=True)
        shutil.copy(ROOT / "LICENSE", notes / "copyright")

        for path in [tree, *tree.rglob("*")]:
            if not path.is_symlink():
                path.chmod(0o755 if path.is_dir() or path.stat().st_mode & 0o100 else 0o644)
        size = sum(p.stat().st_size for p in tree.rglob("*") if p.is_file() and not p.is_symlink()) // 1024
        (tree / "DEBIAN").mkdir(mode=0o755)
        (tree / "DEBIAN" / "control").write_text(
            f"Package: highnative\nVersion: {__version__}\nArchitecture: amd64\n"
            "Maintainer: Md-nexus <Md-nexus@users.noreply.github.com>\n"
            f"Installed-Size: {size}\nDepends: libc6 (>= 2.17)\nSection: devel\nPriority: optional\n"
            "Homepage: https://highnative.pages.dev\n"
            "Description: A programming language you can read before you learn it\n"
            " The hn command, with its shell, editor and writing helper. It brings its own Python.\n",
            encoding="utf-8")

        target = ROOT / "website" / "releases" / f"highnative_{__version__}_amd64.deb"
        target.parent.mkdir(exist_ok=True)
        subprocess.run(["dpkg-deb", "--root-owner-group", "-Zxz", "--build", str(tree), str(target)], check=True)
    return target


if __name__ == "__main__":
    print(build())
