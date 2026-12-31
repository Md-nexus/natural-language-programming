"""Runs real programs through the interpreter: python3 -m unittest discover tests"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Programs(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def run_program(self, source, typed="", name="main", mode=None, extra=None):
        folder = Path(self.folder.name)
        for other, text in (extra or {}).items():
            (folder / f"{other}.hn").write_text(text, encoding="utf-8")
        path = folder / f"{name}.hn"
        path.write_text(source, encoding="utf-8")
        command = [sys.executable, "-m", "highnative", str(path)] + ([mode] if mode else [])
        done = subprocess.run(command, input=typed, capture_output=True, text=True, cwd=ROOT, timeout=30)
        self.assertEqual(done.stderr, "")
        return done.stdout

    def example(self, name):
        return (ROOT / "examples" / f"{name}.hn").read_text(encoding="utf-8")

    def expect(self, source, *wanted, **options):
        output = self.run_program(source, **options)
        for piece in wanted:
            self.assertIn(piece, output)
        return output

    # ---- the three examples -------------------------------------------------

    def test_coffee_shop(self):
        self.expect(self.example("coffee_shop"), "coffee: $3", "That is $9. Place the order?",
                    "Thank you, Ada!", typed="Ada\ncoffee\n3\nyes\n")

    def test_coffee_shop_refuses_zero_and_takes_no(self):
        self.expect(self.example("coffee_shop"), "Please type 1 or more.", "No problem. Come back soon.",
                    typed="Ada\n2\n0\n2\nno\n")

    def test_todo_remembers_between_runs(self):
        source = self.example("todo")
        self.run_program(source, "add\nbuy milk\nquit\n")
        self.expect(source, "1. buy milk", typed="show\nquit\n")
        output = self.run_program(source, "add\ncall Ada\nfinish\nbuy milk\nshow\nquit\n")
        self.assertIn("1. call Ada", output)

    def test_login(self):
        source = self.example("login")
        self.expect(source, "Welcome, ada!", typed="ada\nsecret\nada\nsecret\n")
        saved = (Path(self.folder.name) / "main.kept.json").read_text(encoding="utf-8")
        self.assertNotIn('"secret"', saved)
        self.expect(source, "That username is taken.", "Too many tries.",
                    typed="ada\nada\nx\nada\ny\nada\nz\n")

    # ---- rules --------------------------------------------------------------

    def test_money_and_currencies(self):
        self.expect('set a = $20 / 3; show(a); set b = $1.10 + $2.20; show(b);'
                    'make_currency("KSh"); set c = KSh500 * 2; show(c); set d = KSh4.50; show(d);',
                    "$6.67", "$3.30", "KSh1000", "KSh4.50")

    def test_money_errors(self):
        self.expect("set a = $2 + 3;", "I can't add money in $ and a number.")
        self.expect("set a = $2 + €3;", "I can't mix $ and €.")

    def test_dates(self):
        self.expect('set d = date("28 February 2027") + 5 days; show(d);'
                    'set e = date("31 January 2027") + 1 month; show(e);'
                    'set f = date("29 February 2028") + 1 year; show(f);',
                    "5 March 2027", "28 February 2027", "28 February 2029")
        self.expect("set d = today + 3;", "Name the unit")

    def test_lists_text_and_sorting(self):
        self.expect('set l = ["b", "A", "c"]; sort_a_to_z(l); show(l); set n = count(l); show(n);'
                    'if (l contains "A") { show("has"); } set t = lowercase(trim_spaces("  MILK ")); show(t);'
                    'set k = count_characters(t); show(k); remove("A", from: l); show(l);',
                    "A, b, c\n3\nhas\nmilk\n4\nb, c\n")

    def test_yes_no_maps_and_text(self):
        self.expect('set done = no; show(done); set m = {"a": 1}; remove("a", from: m); set n = count(m); show(n);'
                    'set s = "She said \\"hi\\" {{ok}}"; show(s);', "no\n0\n", 'She said "hi" {ok}')

    def test_random(self):
        self.expect("set d = random_number(from: 2, to: 2); show(d); set w = random_choice([]); show(w);",
                    "2\nnothing")

    def test_loops(self):
        self.expect('repeat 3 times { show("hi"); } set l = ["x", "y"];'
                    'repeat { for_each i in l { show("{position}{i}"); stop; } stop; } show("out");',
                    "hi\nhi\nhi\n1x\nout\n")

    def test_actions_and_outside(self):
        self.expect('set total = 0; define bump using (by) { set outside total = total + by; }'
                    'define double using (n) { answer: n * 2; } bump(2); bump(by: 3);'
                    'set x = double(total); show(x);', "10")
        self.expect("set total = 0; define f { set total = 1; } f();", "set outside total")
        self.expect("set total = 0; define f { add(1, to: total); } f();", "set outside total")

    def test_try_and_end(self):
        self.expect('try { set a = 1 / 0; } if_it_fails { show("caught"); }'
                    'try { end_program(); } if_it_fails { show("wrong"); } show("never");', "caught")
        output = self.run_program('try { end_program(); } if_it_fails { show("wrong"); }')
        self.assertEqual(output, "")

    def test_one_kind_per_name(self):
        self.expect('set age = 5; set age = "five";', '"age" holds a number')

    def test_get_from_another_file(self):
        actions = 'define greet using (who) { show("Hi {who}"); }\ndefine other { show("o"); }'
        self.expect('get greet from actions; greet("Ada");', "Hi Ada", extra={"actions": actions})
        self.expect("get from actions; other();", "o", extra={"actions": actions})
        self.expect("get nope from actions;", 'no action called "nope"', extra={"actions": actions})
        self.expect("get from missing;", "couldn't open the file missing.hn")

    def test_rename_kept_value(self):
        self.run_program("keep tries = 1; set tries = 7;")
        self.expect("keep attempts = 3, was: tries; show(attempts);", "7")

    # ---- error messages ------------------------------------------------------

    def test_messages(self):
        self.expect('set total = 1;\nshow("That is {totl}");', "Line 2", 'Did you mean "total"?')
        self.expect("set a = 1\nset b = 2;", "Line 1", "a ; is missing")
        self.expect("if (yes and no or yes) { }", "parentheses")
        self.expect("set x = 5 show(x);", 'missing before "show"')
        self.expect("set times = 3;", "already uses")
        self.expect("shwo(1);", 'Did you mean "show"?')
        self.expect("stop;", "only works inside a loop")
        self.expect('show("start"); show(oops);', 'I don\'t know what "oops" is.')


if __name__ == "__main__":
    unittest.main()
