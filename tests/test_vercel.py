import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.parse
import http.client
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = "http://127.0.0.1:1"      # what visitors would type; both copies answer to it
PROGRAM = '''keep_for_visitor count = 0;
page home {
    show("Count is {count}.");
    button("Add") { set outside count = count + 1; show("Added."); }
}
'''


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class VercelTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        program = Path(folder.name) / "counter.hn"
        program.write_text(PROGRAM, encoding="utf-8")
        self.folder = Path(folder.name)
        self.ports = [free_port(), free_port()]
        for port in self.ports:
            env = {**os.environ, "HN_COOKIE_KEY": "test-key", "HN_PUBLIC_ADDRESS": PUBLIC, "HN_PORT": str(port)}
            server = subprocess.Popen([sys.executable, "-m", "highnative.vercel", str(program)], cwd=ROOT,
                                      env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.addCleanup(server.wait)
            self.addCleanup(server.kill)
        for port in self.ports:
            for _ in range(100):
                try:
                    socket.create_connection(("127.0.0.1", port), timeout=1).close()
                    break
                except OSError:
                    time.sleep(0.1)

    def ask(self, port, cookie=None, form=None):
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        self.addCleanup(connection.close)
        headers = {"Host": "127.0.0.1:1"}
        if cookie:
            headers["Cookie"] = cookie
        if form:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        connection.request("POST" if form else "GET", "/", urllib.parse.urlencode(form) if form else None, headers)
        reply = connection.getresponse()
        given = reply.getheader("Set-Cookie")
        return reply.read().decode(), given.split(";")[0] if given else cookie

    def form(self, page):
        return {name: re.search(rf'name="{name}" value="([^"]*)"', page).group(1)
                for name in ("token", "version", "button")}

    def test_a_click_can_be_answered_by_another_copy(self):
        first, second = self.ports
        page, cookie = self.ask(first)
        for expected in (1, 2):
            _, cookie = self.ask(second, cookie, self.form(page))
            page, cookie = self.ask(first, cookie)
            self.assertIn(f"Count is {expected}.", page)
            self.assertIn("Added.", page)
        self.assertEqual(list(self.folder.glob("*.json")), [])

    def test_a_changed_cookie_is_not_used(self):
        first = self.ports[0]
        page, cookie = self.ask(first)
        _, cookie = self.ask(first, cookie, self.form(page))
        page, _ = self.ask(first, cookie[:-1] + ("0" if cookie[-1] != "0" else "1"))
        self.assertIn("Count is 0.", page)


if __name__ == "__main__":
    unittest.main()
