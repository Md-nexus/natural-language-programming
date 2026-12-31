"""Starts real websites and clicks through them."""

import os
import re
import subprocess
import sys
import tempfile
import unittest
import http.cookiejar
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Websites(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def write(self, source):
        path = Path(self.folder.name) / "site.hn"
        path.write_text(source, encoding="utf-8")
        return path

    def start(self, source):
        process = subprocess.Popen(
            [sys.executable, "-m", "highnative", str(self.write(source))], cwd=ROOT, text=True,
            stdout=subprocess.PIPE, env={**os.environ, "HN_PORT": "0", "HN_NO_BROWSER": "1"})

        def stop():
            process.kill()
            process.wait()
            process.stdout.close()

        self.addCleanup(stop)
        first = process.stdout.readline()
        found = re.search(r"http://\S+", first)
        self.assertTrue(found, first)
        self.base = found.group(0)
        self.browser = self.new_browser()

    def new_browser(self):
        return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def get(self, address="/"):
        with self.browser.open(self.base + address, timeout=10) as reply:
            return reply.read().decode("utf-8")

    def click(self, page, button="0", address="/", **boxes):
        fields = dict(re.findall(r'name="(token|version)" value="([^"]+)"', page))
        data = urllib.parse.urlencode({**fields, "button": button, **boxes}).encode()
        with self.browser.open(self.base + address, data, timeout=10) as reply:
            return reply.read().decode("utf-8")

    def check(self, source):
        done = subprocess.run([sys.executable, "-m", "highnative", str(self.write(source)), "--check"],
                              cwd=ROOT, capture_output=True, text=True, timeout=30)
        return done.stdout

    def test_cafe_example(self):
        source = (ROOT / "examples" / "cafe.hn").read_text(encoding="utf-8")
        (Path(self.folder.name) / "cafe.svg").write_bytes((ROOT / "examples" / "cafe.svg").read_bytes())
        self.start(source)
        home = self.get()
        self.assertIn('<a href="/drinks">See our drinks</a>', home)
        self.assertIn('href="#guest_book"', home)
        self.assertIn("<svg", self.get("/pictures/cafe.svg"))
        self.assertIn("Coffee: $3", self.get("/drinks"))
        after = self.click(home, box0="<Ada>")
        self.assertIn("Thank you, &lt;Ada&gt;!", after)
        self.assertIn("1. &lt;Ada&gt;", after)
        self.assertNotIn("Thank you", self.get())
        self.assertIn("nothing was done", self.click(home, box0="again"))
        self.assertNotIn("2. ", self.get())

    def test_a_message_from_a_button_that_leaves_goes_to_the_top(self):
        self.start('page home { button("Go") { show("Moved"); go_to(other); } } '
                   'page other { button("Unrelated") { } }')
        after = self.click(self.get())
        self.assertIn('class="message"', after)
        self.assertLess(after.index('class="message"'), after.index("<form"))

    def test_go_to_and_outside(self):
        self.start('set total = 0; page home { button("Add") { set outside total = total + 1; } '
                   'button("Next") { go_to(thanks); } show("Total {total}"); } '
                   'page thanks { show("Thanks {total}"); }')
        after = self.click(self.get())
        self.assertIn("Total 1", after)
        self.assertIn("Thanks 1", self.click(after, button="1"))

    def test_choices_and_numbers(self):
        self.start('page home { set t = drop_down("Title", from: ["Mr.", "Mrs."]); '
                   'set s = radio_buttons("Size", from: ["small", "big"]); set m = checkbox("Milk"); '
                   'set n = number_box("Cups", at_least: 1); '
                   'button("Order") { show("{t} wants {n} {s}, milk: {m}"); } }')
        home = self.get()
        self.assertIn("<select", home)
        self.assertIn('type="radio"', home)
        after = self.click(home, box0="1", box1="1", box2="on", box3="2")
        self.assertIn("Mrs. wants 2 big, milk: yes", after)
        refused = self.click(after, box0="0", box1="0", box3="0")
        self.assertIn("Please check the number", refused)
        self.assertNotIn("wants", refused)

    def test_shop_keeps_a_basket_for_each_visitor(self):
        source = (ROOT / "examples" / "shop.hn").read_text(encoding="utf-8")
        self.start(source)
        home = self.get()
        for piece in ('class="top_menu"', 'class="columns"', 'class="card"', "<th>Item</th>",
                      "<li>Baked daily</li>", "--accent: #2f6b3a"):
            self.assertIn(piece, home)
        ada = self.browser
        added = self.click(self.get("/order"), address="/order", box0="1", box1="2")
        self.assertIn("Added 2 x Honey.", added)
        self.assertIn("Total: $12", self.get("/my_basket"))

        self.browser = self.new_browser()
        self.assertIn("Nothing here yet.", self.get("/my_basket"))

        # the basket is still there after the website restarts
        self.browser = ada
        old = self.base
        self.start(source)
        self.browser = ada
        saved = (Path(self.folder.name) / "site.visitors.json").read_text(encoding="utf-8")
        self.assertIn("2 x Honey", saved)
        for handler in ada.handlers:
            if isinstance(handler, urllib.request.HTTPCookieProcessor):
                cookie = next(iter(handler.cookiejar))
        self.assertNotIn(cookie.value, saved)
        request = urllib.request.Request(self.base + "/my_basket", headers={
            "Cookie": f"hn_visitor_{self.base.rsplit(':', 1)[1]}={cookie.value}"})
        with urllib.request.urlopen(request, timeout=10) as reply:
            self.assertIn("Total: $12", reply.read().decode("utf-8"))
        self.assertNotEqual(old, "")

    def test_messages_are_private(self):
        self.start('page home { button("Hi") { show("secret hello"); } }')
        first, second = self.browser, self.new_browser()
        page = self.get()
        fields = dict(re.findall(r'name="(token|version)" value="([^"]+)"', page))
        data = urllib.parse.urlencode({**fields, "button": "0"}).encode()

        class Stay(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *arguments):
                return None

        jar = next(h.cookiejar for h in first.handlers if isinstance(h, urllib.request.HTTPCookieProcessor))
        with self.assertRaises(urllib.error.HTTPError) as raised:
            urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar), Stay).open(self.base + "/", data)
        raised.exception.close()
        self.browser = second
        self.assertNotIn("secret hello", self.get())
        self.browser = first
        self.assertIn("secret hello", self.get())

    def test_your_own_files(self):
        folder = Path(self.folder.name)
        (folder / "look.css").write_text("h1 { color: red; }", encoding="utf-8")
        (folder / "move.js").write_text("console.log(1)", encoding="utf-8")
        (folder / "banner.html").write_text("<marquee>Sale</marquee>", encoding="utf-8")
        (folder / "sums.py").write_text("def add_tax(price, rate=2):\n    return price * rate\n", encoding="utf-8")
        self.start('use_file("look.css"); use_file("sums.py"); '
                   'page home { use_file("banner.html"); use_file("move.js"); '
                   'set a = add_tax(5); set b = add_tax(5, rate: 3); show("{a} and {b}"); }')
        page = self.get()
        for piece in ('href="/files/look.css"', 'src="/files/move.js"', "<marquee>Sale</marquee>", "10 and 15"):
            self.assertIn(piece, page)
        self.assertIn("color: red", self.get("/files/look.css"))
        with self.assertRaises(urllib.error.HTTPError) as raised:
            self.get("/files/sums.py")
        raised.exception.close()
        self.assertIn("can't find", self.check('use_file("gone.css");'))

    def test_problems_on_a_page(self):
        self.start('page home { set a = ask("Name?"); }')
        shown = self.get()
        self.assertIn("details are in the terminal", shown)
        self.assertNotIn("text_box", shown)
        for address in ("/nowhere", "/pictures/site.hn"):
            with self.assertRaises(urllib.error.HTTPError) as raised:
                self.get(address)
            self.assertEqual(raised.exception.code, 404)
            raised.exception.close()

    def test_mistakes_are_found_before_running(self):
        self.assertIn('page called "home"', self.check('page start { }'))
        self.assertIn("only works in a website", self.check("keep_for_visitor a = 1;"))
        self.assertIn('Did you mean "drinks"', self.check('page home { link("x", to: drink); } page drinks { }'))
        self.assertIn("only works on a page", self.check('heading("x");'))
        self.assertIn("only work on a page", self.check('button("x") { }'))
        self.assertIn("is already a page", self.check('page home { section home { } }'))


if __name__ == "__main__":
    unittest.main()
