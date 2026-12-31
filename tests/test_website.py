"""The website: its pages link to things that exist, and its downloads match their checksums."""

import hashlib
import importlib.util
import re
import tempfile
import unittest
import zipfile
from pathlib import Path
from urllib.parse import unquote
from highnative import __version__  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
NEEDS = importlib.util.find_spec("markdown") is not None


@unittest.skipUnless(NEEDS, "building the website needs the markdown package")
class Website(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("make_site", ROOT / "website" / "make_site.py")
        cls.builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.builder)
        cls.folder = tempfile.TemporaryDirectory()
        cls.out = cls.builder.build(Path(cls.folder.name) / "site", "https://example.test")

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def test_links_lead_somewhere(self):
        broken = []
        for page in self.out.rglob("*.html"):
            if page.parent.name == "playground":
                continue
            for link in re.findall(r'(?:href|src)="([^"#]+)', page.read_text(encoding="utf-8")):
                if link.startswith(("https://", "http://", "data:")):
                    continue
                target = self.out / unquote(link[1:]) if link.startswith("/") else page.parent / unquote(link)
                if not (target / "index.html" if link.startswith("/") and target.is_dir() else target).is_file():
                    broken.append(f"{page.name}: {link}")
        self.assertEqual(broken, [])

    def test_the_pages_are_made_from_high_native(self):
        home = (self.out / "index.html").read_text(encoding="utf-8")
        self.assertIn('<nav class="top_menu">', home)
        self.assertIn("This website is written in High Native.", home)
        self.assertIn("page home", (self.out / "site.hn").read_text(encoding="utf-8"))

    def test_cloudflare_headers_are_at_the_top(self):
        text = (self.out / "_headers").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("/playground/*\n"))
        self.assertIn("Cross-Origin-Embedder-Policy: require-corp", text)
        self.assertFalse((self.out / "playground" / "_headers").exists())

    def test_the_installers_name_the_download(self):
        wheel = self.out / "downloads" / f"highnative-{__version__}-py3-none-any.whl"
        total = hashlib.sha256(wheel.read_bytes()).hexdigest()
        for script in ("install.sh", "install.ps1"):
            text = (self.out / script).read_text(encoding="utf-8")
            self.assertIn(total, text)
            self.assertIn("https://example.test", text)
            self.assertNotIn("__", text.replace("__main__", ""))

    def test_the_package_has_what_it_needs(self):
        names = zipfile.ZipFile(next((self.out / "downloads").glob("*.whl"))).namelist()
        for name in ("highnative/grammar.lark", "highnative/icons/file.ico", "highnative/launch.py"):
            self.assertIn(name, names)


if __name__ == "__main__":
    unittest.main()
