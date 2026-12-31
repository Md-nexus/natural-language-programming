import tempfile
import unittest
from pathlib import Path

from highnative.compiler import Compiler, Problems


def check(code):
    """Returns (mistakes, warnings) as lists of messages."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "t.hn"
        path.write_text(code, encoding="utf-8")
        compiler = Compiler(path)
        try:
            compiler.compile()
        except Problems as found:
            return [p.report(compiler.sources) for p in found.problems], []
        return [], [p.report(compiler.sources) for p in compiler.warnings]


class Kinds(unittest.TestCase):
    def mistake(self, code, words):
        mistakes, _ = check(code)
        self.assertTrue(any(words in m for m in mistakes), mistakes)

    def warning(self, code, words):
        _, warnings = check(code)
        self.assertTrue(any(words in w for w in warnings), warnings)

    def quiet(self, code):
        self.assertEqual(check(code), ([], []))

    def test_name_changes_kind(self):
        self.mistake('set age = 5; set age = "five";', "holds a number")
        self.mistake('keep n = 0; if (yes) { set n = ask("n?"); }', "holds a number")

    def test_mixing_kinds(self):
        self.mistake('set age = 5; show(age + "a");', "can't add")
        self.mistake('set t = ask("?"); if (t is_more_than 3) { show(t); }', "can't compare")
        self.mistake('set age = 5; if (age) { show(age); }', "yes or no")
        self.mistake('set total = 0; add("x", to: total);', "can't add")

    def test_never_true(self):
        self.warning('keep name = ""; if (name is nothing) { set name = ask("?"); }', "never true")
        self.warning('set age = 5; if (age is "5") { show(age); }', "never true")

    def test_stays_quiet_when_unsure(self):
        self.quiet('keep name = nothing; if (name is nothing) { set name = ask("?"); } show(name);')
        self.quiet('set m = {"a": 1}; set x = m["b"]; if (x is nothing) { show("none"); }')
        self.quiet('set x = 1; try { show(x + "a"); } if_it_fails { show("no"); }')
        self.quiet('define f using (a) { answer: a + 1; } show(f(2));')
        self.quiet('set total = $0; set m = {"a": $2}; set total = total + m["a"]; show(total * 2);')
        self.quiet('set due = today + 3 days; if (due is_more_than today) { show(due); }')

    def test_examples_are_clean(self):
        for path in sorted(Path("examples").glob("*.hn")):
            compiler = Compiler(path.resolve())
            compiler.compile()
            self.assertEqual(compiler.warnings, [], path.name)


if __name__ == "__main__":
    unittest.main()
