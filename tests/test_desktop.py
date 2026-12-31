"""Double-click opening, and starting High Native the way each system does."""

import os
import site
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Desktop(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        home = self.folder.name
        self.env = {**os.environ, "HOME": home, "PYTHONUSERBASE": site.getuserbase(), "XDG_DATA_HOME": f"{home}/data", "XDG_CONFIG_HOME": f"{home}/config"}

    def hn(self, *arguments, typed=""):
        return subprocess.run([sys.executable, str(ROOT / "hn.py"), *arguments], cwd=self.folder.name, env=self.env,
                              input=typed, capture_output=True, text=True, encoding="utf-8", timeout=90)

    def test_opening_waits_before_closing(self):
        path = Path(self.folder.name) / "my program.hn"
        path.write_text('set p = ₦5; show(p);', encoding="utf-8")
        done = self.hn("--open", str(path), typed="yes\n\n")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("₦5", done.stdout)
        self.assertIn("Press Enter to close", done.stdout)

    def test_new_files_are_asked_about_once(self):
        path = Path(self.folder.name) / "new.hn"
        path.write_text('show("ran");', encoding="utf-8")
        self.assertNotIn("ran\n", self.hn("--open", str(path), typed="no\n\n").stdout)
        self.assertIn("ran\n", self.hn("--open", str(path), typed="yes\n\n").stdout)
        self.assertNotIn("Type yes", self.hn("--open", str(path), typed="\n").stdout)
        path.write_text('show("changed");', encoding="utf-8")
        self.assertIn("Type yes", self.hn("--open", str(path), typed="no\n\n").stdout)

    def test_hidden_website_stops_by_itself(self):
        self.env.update(HN_NO_BROWSER="1", HN_IDLE="2", HN_PORT="0", HN_TRUST="1")
        path = Path(self.folder.name) / "site.hn"
        path.write_text('page home { show("Hi"); }', encoding="utf-8")
        done = self.hn("--open-website", str(path))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        path.write_text('page home { show(; }', encoding="utf-8")
        self.assertEqual(self.hn("--open-website", str(path)).returncode, 1)

    # On Windows this changes the real registry, so it only runs on the test machines.
    @unittest.skipIf(sys.platform == "win32" and not os.environ.get("CI"), "would change this computer")
    def test_setting_up_and_removing(self):
        done = self.hn("--setup")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        home = Path(self.folder.name)
        if sys.platform == "win32":
            import winreg
            command = winreg.QueryValue(winreg.HKEY_CURRENT_USER, r"Software\Classes\HighNative.File\shell\open\command")
            self.assertIn("--open", command)
        elif sys.platform == "darwin":
            app = home / "Applications" / "High Native.app"
            self.assertIn(b"org.highnative.launcher", (app / "Contents" / "Info.plist").read_bytes())
        else:
            entry = home / "data" / "applications" / "high-native.desktop"
            self.assertIn("--open %f", entry.read_text(encoding="utf-8"))
            self.assertIn("Icon=high-native", entry.read_text(encoding="utf-8"))
            website = entry.with_name("high-native-website.desktop").read_text(encoding="utf-8")
            self.assertIn("--open-website %f", website)
            self.assertIn("Terminal=false", website)
            icons = home / "data" / "icons" / "hicolor"
            self.assertTrue((icons / "256x256" / "apps" / "high-native.png").exists())
            for name in ("text-x-highnative.svg", "text-x-highnative-website.svg"):
                self.assertTrue((icons / "scalable" / "mimetypes" / name).exists(), name)
        self.assertEqual(self.hn("--remove-setup").returncode, 0)


if __name__ == "__main__":
    unittest.main()
