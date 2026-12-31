"""Installs libraries: a folder or Git repository holding <name>.hn (docs/RULEBOOK.md)."""

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

HOME = "hn_libraries"       # kept next to your program


def _links(folder, names):
    """Left out of the copy: Git's own files, and links that could point anywhere."""
    return [n for n in names if n == ".git" or (Path(folder) / n).is_symlink()]


def install(source, into=Path(".")):
    """Returns (worked, what to say)."""
    local = Path(source)
    if not local.is_dir() and not source.startswith("https://"):
        return False, "Give a folder, or a Git address that starts with https://."
    last = local.resolve().name if local.is_dir() else source.rstrip("/").rsplit("/", 1)[-1]
    name = last.removesuffix(".git").replace("-", "_")
    if not re.fullmatch(r"[^\W\d]\w*", name):
        return False, f'"{name}" can\'t be a library name. Use letters, numbers and underscores.'
    target = Path(into) / HOME / name
    if target.exists():
        return False, f"{name} is already installed. To replace it, delete {target} first."
    with tempfile.TemporaryDirectory() as workspace:
        if not local.is_dir():
            local = Path(workspace) / name
            try:
                done = subprocess.run(["git", "clone", "--quiet", "--depth", "1", "--", source, str(local)],
                                      capture_output=True, text=True, timeout=120)
            except (OSError, subprocess.TimeoutExpired):
                return False, "I couldn't run git to fetch that library."
            if done.returncode:
                return False, "I couldn't fetch that library. Check the address."
        if not (local / f"{name}.hn").is_file():
            return False, f"That isn't a library: it has no file called {name}.hn."
        shutil.copytree(local, target, ignore=_links)
    return True, (f"Installed {name}. Use it with:  get from {name};\n"
                  "A library can do anything your own program can, so only install ones you trust.")
