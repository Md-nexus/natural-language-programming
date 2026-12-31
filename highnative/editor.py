"""hn --edit: an editor in your browser that only this computer can reach."""

import codecs
import json
import os
import re
import secrets
import signal
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import helper

PAGES = Path(__file__).resolve().parent / "editor"
NAME = re.compile(r"[^/\\:*?\"<>|\x00]+\.hn")
MODES = {"run": [], "check": ["--check"], "test": ["--test"]}
LIMIT = 100_000


class Run:
    """One program running apart from the editor, so it can be stopped."""

    def __init__(self, path, mode):
        command = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, "-m", "highnative"]
        root = str(Path(__file__).resolve().parent.parent)
        env = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8", "HN_EDITOR": "1",
               "PYTHONPATH": os.pathsep.join(filter(None, [root, os.environ.get("PYTHONPATH")]))}
        self.process = subprocess.Popen(command + [str(path)] + MODES[mode], cwd=path.parent, env=env,
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                        start_new_session=sys.platform != "win32")
        self.said = ""
        self.lock = threading.Lock()
        self.reader = threading.Thread(target=self.read, daemon=True)
        self.reader.start()

    def read(self):
        decode = codecs.getincrementaldecoder("utf-8")("replace").decode
        while chunk := self.process.stdout.read1(4096):
            with self.lock:
                if len(self.said) < LIMIT:
                    self.said += decode(chunk)

    def news(self, start):
        running = self.process.poll() is None
        if not running:
            self.reader.join(1)
        with self.lock:
            return {"text": self.said[start:], "next": len(self.said), "running": running}

    def type(self, line):
        try:
            self.process.stdin.write((line + "\n").encode("utf-8"))
            self.process.stdin.flush()
        except (OSError, ValueError):
            pass                                    # it has already ended

    def stop(self):
        if self.process.poll() is None:
            # Ends what it started too: the standalone build runs the program as a child of a launcher.
            if sys.platform == "win32":
                subprocess.run([os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "taskkill.exe"), "/F", "/T", "/PID", str(self.process.pid)], capture_output=True)
            else:
                try:
                    os.killpg(self.process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            self.process.wait()
        self.reader.join(1)
        pipes = [self.process.stdin]
        if not self.reader.is_alive():              # closing a pipe that is still being read would hang
            pipes.append(self.process.stdout)
        for pipe in pipes:
            try:
                pipe.close()
            except OSError:
                pass


def server(folder, first, port=0):
    """Returns (the server, its address)."""
    folder = Path(folder).resolve()
    token = secrets.token_hex(16)
    state = {"run": None}
    changing = threading.Lock()                     # two requests at once must not start two programs

    def files():
        return sorted(p.name for p in folder.glob("*.hn") if p.is_file())

    def place(name):
        if not isinstance(name, str) or not NAME.fullmatch(name):
            raise ValueError("A program's name ends in .hn and has no slashes.")
        return folder / name

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, status, kind, body):
            body = body if isinstance(body, bytes) else body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def ours(self):
            # Refuses other websites, including ones that point their own name at this computer.
            return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

        def do_GET(self):
            if not self.ours():
                return self.send(403, "text/plain", "Not allowed")
            if self.path == f"/?key={token}":
                page = (PAGES / "index.html").read_text(encoding="utf-8")
                return self.send(200, "text/html; charset=utf-8", page.replace("{{KEY}}", token))
            if self.path == "/helper.js":
                return self.send(200, "text/javascript; charset=utf-8", (PAGES / "helper.js").read_bytes())
            if self.path == "/words.json":
                return self.send(200, "application/json", json.dumps(helper.words()))
            self.send(404, "text/plain", "Not found")

        def do_POST(self):
            if not self.ours() or not secrets.compare_digest(self.headers.get("X-HN-Key") or "", token):
                return self.send(403, "text/plain", "Not allowed")
            try:
                asked = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                answer = self.do(self.path, asked)
            except (ValueError, KeyError, OSError) as error:
                return self.send(400, "application/json", json.dumps({"problem": str(error)}))
            self.send(200, "application/json", json.dumps(answer))

        def do(self, what, asked):
            run = state["run"]
            if what == "/files":
                return {"files": files(), "first": first, "folder": str(folder)}
            if what == "/open":
                path = place(asked["name"])
                return {"text": path.read_text(encoding="utf-8-sig") if path.is_file() else ""}
            if what == "/save":
                place(asked["name"]).write_text(asked["text"], encoding="utf-8", newline="\n")
                return {"files": files()}
            if what == "/run":
                path = place(asked["name"])
                path.write_text(asked["text"], encoding="utf-8", newline="\n")
                with changing:
                    if state["run"]:
                        state["run"].stop()
                    state["run"] = Run(path, asked["mode"])
                return {}
            if what == "/output":
                return run.news(int(asked["start"])) if run else {"text": "", "next": 0, "running": False}
            if what == "/input" and run:
                run.type(str(asked["line"]))
            if what == "/stop" and run:
                run.stop()
            return {}

    made = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    made.stop_run = lambda: state["run"] and state["run"].stop()
    return made, f"http://127.0.0.1:{made.server_port}/?key={token}"


def edit(target=None):
    target = Path(target or ".").resolve()
    folder, first = (target, "") if target.is_dir() else (target.parent, target.name)
    if not folder.is_dir() or (first and not NAME.fullmatch(first)):
        print("Use: hn --edit program.hn   (or a folder)")
        return 2
    made, address = server(folder, first)
    print(f"Your editor is at {address}\nPress Ctrl+C to close it.", flush=True)
    if not os.environ.get("HN_NO_BROWSER"):
        webbrowser.open(address)
    def close(*_):
        raise KeyboardInterrupt

    for name in ("SIGTERM", "SIGHUP"):             # closing the terminal stops the program too
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), close)
    try:
        made.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        made.stop_run()
        made.server_close()
    return 0
