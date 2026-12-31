"""Defaults, several answers, your own kinds, patterns, time, programs and databases."""

import unittest

import test_programs


class More(unittest.TestCase):
    setUp = test_programs.Programs.setUp
    run_program = test_programs.Programs.run_program
    expect = test_programs.Programs.expect

    def test_defaults_and_several_answers(self):
        self.expect('define greet using (name, greeting = "Hello") { answer: "{greeting}, {name}"; } '
                    'define pair using (a, b = 2) { answer: a, b; } set x, y = pair(1); '
                    'set p = greet("Ada"); set q = greet("Bo", greeting: "Hi"); show("{p} {q} {x}{y}");',
                    "Hello, Ada Hi, Bo 12")

    def test_your_own_kinds(self):
        self.expect('thing Car using (make, colour = "red") { '
                    'define describe { answer: this.colour; } } '
                    'set c = Car("BMW"); set m = c.make; show(m);', "BMW")
        self.expect('thing Car using (make, colour = "red") { '
                    'define paint using (to) { set this.colour = to; } define look { answer: this.colour; } } '
                    'set c = Car("BMW"); c.paint("blue"); set now_is = c.look(); show(now_is); '
                    'set c.make = "VW"; show(c);', "blue", "Car (make: VW, colour: blue)")

    def test_patterns_time_and_together(self):
        self.expect('set f = find_pattern("a1 b22", pattern: "[0-9]+"); show(f);', "1, 22")
        self.expect('set t = make_time("2027-01-05 14:30", zone: "Africa/Lagos"); '
                    'set u = in_zone(t + 2 hours, zone: "UTC"); set h = u.hour; show(h);', "15")
        self.expect('together { set a = 1 + 1; set b = "x"; } show("{a}{b}");', "2x")

    def test_programs_and_databases(self):
        self.expect('set out = run_program("echo", inputs: ["hi"]); show(out);', "hi")
        self.expect('run_sql("shop.db", command: "create table if not exists t (n text)"); '
                    'run_sql("shop.db", command: "insert into t values (?)", values: ["tea"]); '
                    'set rows = run_sql("shop.db", command: "select n from t"); show(rows);', "n: tea")


if __name__ == "__main__":
    unittest.main()
