"""Text places, counting from the end, repeated text and nested values."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Values(unittest.TestCase):
    def test_text_places_repeats_and_nesting(self):
        program = """set s = "hello";
show(s[1]);
show(s[-1]);
set x = [1, 2, 3];
show(x[-1]);
show("ab" * 3);
show([[1, 2], [3]]);
define make_adder using (n) {
    define add_n using (v) { answer: v + n; }
    answer: add_n;
}
set add_three = make_adder(3);
show(add_three(4));
"""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "values.hn"
            path.write_text(program, encoding="utf-8")
            done = subprocess.run([sys.executable, str(ROOT / "hn.py"), str(path)], capture_output=True,
                                  text=True, encoding="utf-8", timeout=30)
        self.assertEqual(done.stdout.split("\n")[:-1], ["h", "o", "3", "ababab", "[1, 2], [3]", "7"],
                         done.stdout + done.stderr)


if __name__ == "__main__":
    unittest.main()
