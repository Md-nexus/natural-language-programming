"""Accounts, email and effects on a real running website."""

import json
import os
import socketserver
import threading
import unittest
from pathlib import Path
from unittest import mock

import test_websites
from highnative import mail, runtime

SITE = """
keep notes = {};
page home {
    set me = signed_in_name();
    if (me is nothing) {
        set name = text_box("Name");
        set secret = password_box("Password");
        button("Create") { set made = sign_up(name, password: secret); if (not made) { show("Taken."); } }
        button("Sign in") { set ok = sign_in(name, password: secret); if (not ok) { show("Wrong."); } }
    } otherwise {
        heading("Hello {me}");
        button("Sign out") { sign_out(); }
    }
}
style heading { appear: "rise"; }
"""


class Accounts(unittest.TestCase):
    setUp = test_websites.Websites.setUp
    write = test_websites.Websites.write
    start = test_websites.Websites.start
    new_browser = test_websites.Websites.new_browser
    get = test_websites.Websites.get
    click = test_websites.Websites.click

    def test_sign_up_out_and_in(self):
        self.start(SITE)
        first = self.browser
        page = self.click(self.get(), box0="Ada", box1="correct horse")
        self.assertIn("Hello Ada", page)
        self.assertIn("animation: hn_rise", page)
        self.assertIn('addEventListener("submit"', page)

        self.browser = self.new_browser()
        other = self.get()
        self.assertNotIn("Hello", other)
        self.assertIn("Taken.", self.click(other, box0="ADA", box1="another one"))
        self.assertIn("8 to 200", self.click(self.get(), box0="Bo", box1="short"))
        self.assertIn("Wrong.", self.click(self.get(), button="1", box0="Ada", box1="wrong one"))
        self.assertIn("Hello Ada", self.click(self.get(), button="1", box0="ada", box1="correct horse"))

        signed_out = self.click(self.get())
        self.assertNotIn("Hello", signed_out)
        self.browser = first
        self.assertIn("Hello Ada", self.get())      # signing out elsewhere leaves this browser alone

        saved = (Path(self.folder.name) / "site.accounts.json").read_text(encoding="utf-8")
        self.assertNotIn("correct horse", saved)
        self.assertEqual(list(json.loads(saved)["people"]), ["ada"])

    def test_too_many_wrong_passwords(self):
        self.start(SITE)
        for _ in range(5):
            self.click(self.get(), button="1", box0="Ada", box1="guessing")
        self.assertIn("Too many", self.click(self.get(), button="1", box0="Ada", box1="guessing"))


class Mail(unittest.TestCase):
    def test_sends_to_a_server(self):
        got = []

        class Smtp(socketserver.StreamRequestHandler):
            def handle(self):
                self.wfile.write(b"220 hi\r\n")
                data = False
                for line in self.rfile:
                    if data:
                        if line == b".\r\n":
                            data = False
                            self.wfile.write(b"250 ok\r\n")
                        else:
                            got.append(line.decode())
                        continue
                    command = line[:4].upper()
                    data = command == b"DATA"
                    self.wfile.write(b"354 go\r\n" if data else b"221 bye\r\n" if command == b"QUIT" else b"250 ok\r\n")
                    if command == b"QUIT":
                        break

        with socketserver.ThreadingTCPServer(("127.0.0.1", 0), Smtp) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            settings = {"HN_EMAIL_SERVER": f"127.0.0.1:{server.server_address[1]}", "HN_EMAIL_FROM": "me@example.com"}
            with mock.patch.dict(os.environ, settings, clear=True):
                mail.send_email("you@example.com", "Order\nready", "Come and get it.")
                with self.assertRaises(runtime.Failure):
                    mail.send_email("you@example.com, them@example.com", "Hi", "x")
            server.shutdown()
        text = "".join(got)
        self.assertIn("Subject: Order ready", text)
        self.assertIn("Come and get it.", text)

    def test_says_when_not_set_up(self):
        with mock.patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(runtime.Failure, "HN_EMAIL_SERVER"):
            mail.send_email("you@example.com", "Hi", "x")


if __name__ == "__main__":
    unittest.main()
