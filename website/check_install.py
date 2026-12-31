"""Builds the website, serves it here and installs High Native from it, as a visitor would.

python3 website/check_install.py     uses a scratch folder; your own computer is not changed.
"""

import functools
import http.server
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from make_site import build


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *arguments):
        pass


def main():
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(folder / "site")))
        address = f"http://127.0.0.1:{server.server_port}"
        site = build(folder / "site", address)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        env = {**os.environ, "HN_HOME": str(folder / "home"), "HN_BIN": str(folder / "bin"), "HN_NO_PATH": "1",
               "HN_NO_SETUP": "1",
               "PYTHONUTF8": "1"}
        env.pop("PYTHONPATH", None)
        windows = sys.platform == "win32"
        installer = (["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", f"irm {address}/install.ps1 | iex"]
                     if windows else ["sh", str(site / "install.sh")])
        subprocess.run(installer, env=env, check=True, timeout=240)
        hn = folder / "home" / "bin" / "hn.cmd" if windows else folder / "bin" / "hn"
        program = folder / "hello.hn"
        program.write_text('show("installed and running");', encoding="utf-8")
        done = subprocess.run([str(hn), str(program)], env=env, cwd=folder, capture_output=True, encoding="utf-8",
                              check=True, timeout=60)
        assert "installed and running" in done.stdout, done.stdout + done.stderr
        shell = subprocess.run([str(hn), "--shell"], input="show(6 * 7);\nexit\n", env=env, cwd=folder,
                               capture_output=True, encoding="utf-8", check=True, timeout=60)
        assert "42" in shell.stdout, shell.stdout + shell.stderr
        if (folder / "home" / "venv").is_dir():       # the Python route, not the build with Python inside
            python = folder / "home" / "venv" / ("Scripts/python.exe" if windows else "bin/python")
            subprocess.run([str(python), "-c", "from highnative.editor import PAGES\n"
                            "assert (PAGES / 'index.html').is_file() and (PAGES / 'helper.js').is_file()"],
                           env=env, cwd=folder, check=True, timeout=60)
        server.shutdown()
    print("The installer works.")


if __name__ == "__main__":
    main()
