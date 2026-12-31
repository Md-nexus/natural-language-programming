"""Tries the built program with nothing on PATH, so it can't be borrowing an installed Python."""

import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

HN = Path(__file__).resolve().parent.parent / "dist" / "hn" / ("hn.exe" if sys.platform == "win32" else "hn")
env = {**os.environ, "PATH": "", "PYTHONUTF8": "1"}
env.pop("PYTHONPATH", None)


def hn(*arguments):
    done = subprocess.run([str(HN), *arguments], env=env, cwd=folder, capture_output=True,
                          encoding="utf-8", errors="replace", timeout=120)
    print("hn", *arguments, "->", done.returncode, done.stdout, done.stderr)
    assert done.returncode == 0, "it failed"
    return done.stdout


def editor():
    """The editor opens, runs a program, and Stop really stops it."""
    windows = sys.platform == "win32"
    opened = subprocess.Popen([str(HN), "--edit", "."], env={**env, "HN_NO_BROWSER": "1"}, cwd=folder,
                              stdout=subprocess.PIPE, encoding="utf-8", start_new_session=not windows)
    try:
        base, key = opened.stdout.readline().split()[-1].split("/?key=")

        def post(what, **body):
            request = urllib.request.Request(base + what, json.dumps(body).encode(), {"X-HN-Key": key})
            with urllib.request.urlopen(request, timeout=30) as reply:
                return json.load(reply)

        post("/run", name="a.hn", text='show("began"); wait(8); write_file("late.txt", "x");', mode="run")
        end = time.time() + 60
        while "began" not in post("/output", start=0)["text"]:
            assert time.time() < end, "the program never started"
            time.sleep(0.2)
        post("/stop")
        time.sleep(10)
        assert not Path(folder, "late.txt").exists(), "Stop left the program running"
    finally:
        if windows:
            subprocess.run([os.path.join(os.environ["SystemRoot"], "System32", "taskkill.exe"),
                            "/F", "/T", "/PID", str(opened.pid)], capture_output=True)
        else:
            os.killpg(opened.pid, signal.SIGKILL)
        opened.wait()


with tempfile.TemporaryDirectory() as folder:
    Path(folder, "hello.hn").write_text('show("Hello from High Native");', encoding="utf-8")
    Path(folder, "site.hn").write_text('style heading { colour: "green"; }\npage home { heading("Hi"); }', encoding="utf-8")
    assert "High Native" in hn("--version")
    assert "Hello from High Native" in hn("hello.hn")
    Path(folder, "library.hn").write_text('show(use_python("statistics.median", inputs: [[3, 1, 2]]));', encoding="utf-8")
    assert "2" in hn("library.hn")
    hn("--publish", "site.hn", "plain")
    assert "Hi</h1>" in Path(folder, "plain", "index.html").read_text(encoding="utf-8")
    hn("--publish", "--server", "site.hn", "server")
    assert Path(folder, "server", "highnative", "web.py").is_file()
    editor()
print("The standalone program works.")
