"""The two showcase programs keep working."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Market(unittest.TestCase):
    def run_market(self, name, typed="", *extra):
        with tempfile.TemporaryDirectory() as folder:
            for file in ("market.hn", "market_rules.hn"):
                shutil.copy(ROOT / "examples" / file, folder)
            done = subprocess.run([sys.executable, "-m", "highnative", str(Path(folder) / name), *extra],
                                  cwd=ROOT, input=typed, capture_output=True, text=True, encoding="utf-8",
                                  env={**os.environ, "PYTHONIOENCODING": "utf-8"}, timeout=30)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return done.stdout

    def test_its_rules_pass(self):
        self.assertIn("4 passed, 0 failed.", self.run_market("market_rules.hn", "", "--test"))

    def test_testing_does_not_wait_at_a_question(self):
        program = ('repeat { set name = ask("Name?"); if (name is "q") { stop; } }\n'
                   'define test_sum { check_that(1 + 1 is 2); }\n'
                   'define test_asks { set x = ask("Still there?"); }\n')
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "loop.hn").write_text(program, encoding="utf-8")
            done = subprocess.run([sys.executable, "-m", "highnative", str(Path(folder) / "loop.hn"), "--test"],
                                  cwd=ROOT, input="q\n", capture_output=True, text=True, timeout=30)
        self.assertIn("Passed: test_sum", done.stdout)
        self.assertIn("A test can't ask a question", done.stdout)
        self.assertIn("1 passed, 1 failed.", done.stdout)

    def test_a_sale_and_a_report(self):
        out = self.run_market("market.hn", "Sell\nRice\n10\ny\nMilk\n9\nn\nReport\nClose\n")
        self.assertIn("There are only 6 of Milk.", out)
        self.assertIn("Total: $108", out)
        self.assertIn("Money taken: $108", out)
        self.assertIn("Order soon: Bread", out)
