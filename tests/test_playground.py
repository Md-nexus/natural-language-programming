"""The browser playground: what it ships, and the part that runs programs."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "playground"))
from build import build  # noqa: E402

DRIVE = """
import sys, json
from pathlib import Path
import runner
out, work = Path(sys.argv[1]), Path(sys.argv[2])
for name, files in json.loads((out / "examples.json").read_text(encoding="utf-8")).items():
    for file, text in files.items():
        (work / file).write_text(text, encoding="utf-8")
answers = iter(["Ada", "tea", "2", "yes"])
runner.run(work, "coffee_shop.hn", "", lambda question, secret: next(answers))
runner.run(work, "market_rules.hn", "--test", None)
(work / "site.hn").write_text('page home { show("x"); }', encoding="utf-8")
runner.run(work, "site.hn", "", None)
(work / "count.hn").write_text("keep runs = 0; set runs = runs + 1; show(runs);", encoding="utf-8")
runner.run(work, "count.hn", "", None)
runner.run(work, "count.hn", "", None)
"""


class Playground(unittest.TestCase):
    def test_build_runs_the_examples(self):
        with tempfile.TemporaryDirectory() as folder:
            out, unpacked, work = (Path(folder) / name for name in ("out", "unpacked", "work"))
            build(out)
            for name in ("index.html", "worker.js", "vercel.json", "highnative.zip", "examples.json"):
                self.assertTrue((out / name).is_file(), name)
            zipfile.ZipFile(out / "highnative.zip").extractall(unpacked)
            work.mkdir()
            # Started the way the browser starts it: found from the current folder, which each run leaves.
            done = subprocess.run([sys.executable, "-c", DRIVE, str(out), str(work)], cwd=unpacked, capture_output=True,
                                  encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"}, timeout=120)
            self.assertEqual(done.returncode, 0, done.stderr)
            for piece in ("Thank you, Ada!", "4 passed, 0 failed", "Websites don't run", "press Forget saved values"):
                self.assertIn(piece, done.stdout)


if __name__ == "__main__":
    unittest.main()
