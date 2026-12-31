"""Account upkeep, payments and publishing."""

import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import unittest
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

import test_websites
from highnative import publish, shapes

SITE = """
keep_for_visitor basket = [];
page home {
    set me = signed_in_name();
    set reference = address_value("reference");
    if (basket contains "tea") { show("Has tea"); } otherwise { show("No tea"); }
    if (me is nothing) {
        button("Add") { add("tea", to: basket); }
        button("Create") { set made = sign_up("ada@example.com", password: "correct horse"); }
        button("Sign in") { set ok = sign_in("ada@example.com", password: "correct horse"); }
    } otherwise {
        button("Sign out") { sign_out(); }
        button("Delete") { set gone = delete_account("correct horse"); }
    }
    button("Pay") { start_payment(50, currency: "usd", email: "ada@example.com"); }
    if (not (reference is nothing)) {
        button("Confirm") { set paid = take_payment(reference); show("Paid: {paid}"); }
    }
}
"""


class Online(unittest.TestCase):
    setUp = test_websites.Websites.setUp
    write = test_websites.Websites.write
    start = test_websites.Websites.start
    new_browser = test_websites.Websites.new_browser
    get = test_websites.Websites.get
    click = test_websites.Websites.click

    def test_values_follow_the_account_not_the_browser(self):
        self.start(SITE)
        self.click(self.get())                                  # a guest adds
        self.assertIn("Has tea", self.click(self.get(), button="1"))     # it moves to the new account
        self.assertIn("No tea", self.click(self.get()))      # signed out: nothing left behind
        self.assertIn("Has tea", self.click(self.get(), button="2"))
        self.assertIn("No tea", self.click(self.get(), button="1"))     # deleted
        saved = json.loads((Path(self.folder.name) / "site.visitors.json").read_text(encoding="utf-8"))
        self.assertNotIn("account:ada@example.com", saved)

    def test_a_payment_is_taken_once(self):
        with mock.patch.dict(os.environ, {"HN_PAYMENTS": "test"}):
            self.start(SITE)
            self.click(self.get(), button="3")
            path = Path(self.folder.name) / "site.payments.json"
            reference, kept = next(iter(json.loads(path.read_text(encoding="utf-8")).items()))
            self.assertEqual(kept["currency"], "USD")
            self.assertIn(reference, path.read_text(encoding="utf-8"))
            page = f"/?reference={reference}"
            self.assertIn("Paid: 50", self.click(self.get(page), button="4", address=page))
            self.assertIn("Paid: nothing", self.click(self.get(page), button="4", address=page))


class Paystack(unittest.TestCase):
    """The plug-in in examples, against a stand-in that answers as Paystack does."""

    setUp = test_websites.Websites.setUp
    write = test_websites.Websites.write
    start = test_websites.Websites.start
    new_browser = test_websites.Websites.new_browser
    get = test_websites.Websites.get
    click = test_websites.Websites.click

    def test_pay_and_confirm(self):
        asked, paid = [], set()

        class Stand(BaseHTTPRequestHandler):
            def log_message(self, *arguments):
                pass

            def answer(self, data):
                body = json.dumps({"status": True, "data": data}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self):
                sent = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                asked.append((self.path, self.headers["Authorization"], sent))
                self.answer({"authorization_url": "https://checkout.example/" + sent["reference"]})

            def do_GET(self):
                reference = self.path.rsplit("/", 1)[1]
                self.answer({"status": "success" if reference in paid else "abandoned",
                             "amount": 5000, "currency": "NGN"})

        stand = ThreadingHTTPServer(("127.0.0.1", 0), Stand)
        threading.Thread(target=stand.serve_forever, daemon=True).start()
        self.addCleanup(stand.server_close)
        self.addCleanup(stand.shutdown)
        plugin = Path(__file__).resolve().parent.parent / "examples" / "paystack.py"
        source = plugin.read_text(encoding="utf-8").replace(
            "https://api.paystack.co", f"http://127.0.0.1:{stand.server_address[1]}")
        (Path(self.folder.name) / "paystack.py").write_text(source, encoding="utf-8")

        with mock.patch.dict(os.environ, {"HN_PAYMENTS": "paystack.py", "PAYSTACK_SECRET_KEY": "sk_test_fake",
                                          "NO_PROXY": "127.0.0.1"}):
            self.start(SITE.replace('50, currency: "usd"', '50, currency: "NGN"'))
        fields = dict(re.findall(r'name="(token|version)" value="([^"]+)"', self.get()))
        request = urllib.request.Request(self.base + "/", urllib.parse.urlencode({**fields, "button": "3"}).encode(),
                                         {"X-HN": "1"})
        with self.browser.open(request, timeout=10) as reply:
            checkout = reply.headers["X-HN-Go"]

        path, key, sent = asked[0]
        self.assertEqual((path, key, sent["amount"]), ("/transaction/initialize", "Bearer sk_test_fake", 5000))
        self.assertEqual(checkout, "https://checkout.example/" + sent["reference"])
        page = "/" + sent["callback_url"].split("/", 3)[3]
        self.assertIn("Paid: nothing", self.click(self.get(page), button="4", address=page))
        paid.add(sent["reference"])
        self.assertIn("Paid: 50", self.click(self.get(page), button="4", address=page))
        self.assertIn("Paid: nothing", self.click(self.get(page), button="4", address=page))


class Shapes(unittest.TestCase):
    setUp = test_websites.Websites.setUp
    write = test_websites.Websites.write
    start = test_websites.Websites.start
    new_browser = test_websites.Websites.new_browser
    get = test_websites.Websites.get
    click = test_websites.Websites.click

    def start_car(self):
        examples = Path(__file__).resolve().parent.parent / "examples"
        for picture in ("car_one.jpg", "car_terra.jpg", "car_gt.jpg"):
            (Path(self.folder.name) / picture).write_bytes((examples / picture).read_bytes())
        self.start((examples / "car.hn").read_text(encoding="utf-8"))

    def test_the_car_updates_without_reloading(self):
        self.start_car()
        page = self.get()
        # The backdrop has extra class names, and still needs its drawing script.
        self.assertIn('class="hn3d blueprint behind"', page)
        self.assertIn("canvas.hn3d.behind", page)
        self.assertIn('addEventListener("submit"', page)
        studio = self.get("/studio")
        self.assertIn('title="Ocean"', studio)
        def press(page, label):
            value = re.search(rf'value="(\d+)"[^>]*(?:title="{label}"|>{label}<)', page).group(1)
            return self.click(page, button=value, address="/studio")

        self.assertIn('aria-label="Ocean" aria-pressed="true"', press(studio, "Ocean"))
        self.assertIn("Rear wing on or off", studio)
        terra = press(self.get("/studio"), "Terra")
        self.assertIn("Studio: Terra", terra)
        self.assertIn("Roof rails on or off", terra)
        self.assertNotIn("Rear wing on or off", terra)
        gt = press(terra, "GT")
        self.assertIn("Side strip: Silver", gt)
        dealers = self.click(self.get("/dealers"), address="/dealers", city="")
        self.assertIn('</button></p><p class="message"', dealers)

    def test_the_car_pages_are_readable(self):
        self.start_car()
        page = self.get()
        self.assertIn('<svg class="icon"', page)
        self.assertIn('class="as_button"', page)
        self.assertIn('class="burger"', page)
        self.assertIn('<footer class="footer">', page)
        self.assertIn('<link rel="icon" href="data:,">', page)
        self.assertIn("/pictures/car_terra.jpg", page)
        self.assertIn("--card: color-mix(in srgb, var(--text) 8%, var(--page))", page)
        self.assertIn("--on-accent: #fff", page)
        after = self.click(self.get("/dealers"), address="/dealers", city="Lagos")
        self.assertIn("Victoria Island: open 9 to 6", after)

    @unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
    def test_the_3d_script_can_be_read(self):
        script = shapes.SCRIPT.split("<script>")[1].split("</script>")[0]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "shapes.js"
            path.write_text(script, encoding="utf-8")
            done = subprocess.run([shutil.which("node"), "--check", str(path)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)


class Publishing(unittest.TestCase):
    def made(self, program):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "site.hn"
        path.write_text(program, encoding="utf-8")
        (path.parent / "site.accounts.json").write_text("{}", encoding="utf-8")
        worked, said = publish.publish(path)
        self.assertTrue(worked, said)
        return path.parent / "site_published"

    def test_a_page_that_only_shows_becomes_files(self):
        out = self.made('page home { heading("Hello"); }')
        self.assertIn("Hello", (out / "index.html").read_text(encoding="utf-8"))
        self.assertFalse((out / "highnative").exists())

    def test_a_page_with_buttons_becomes_a_server(self):
        out = self.made('page home { button("Hi") { show("Hi"); } }')
        self.assertTrue((out / "start.py").is_file())
        self.assertTrue((out / "app" / "site.hn").is_file())
        self.assertEqual(list(out.rglob("*.accounts.json")), [])


if __name__ == "__main__":
    unittest.main()
