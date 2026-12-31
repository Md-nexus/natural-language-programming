"""Actions as values, sets, kinds of problem, deep changes, long text and the rest of the gaps."""

import os
import re
import subprocess
import sys
import time
import unittest
import urllib.request
from pathlib import Path

import test_programs
import test_websites


class Programs(unittest.TestCase):
    setUp = test_programs.Programs.setUp
    run_program = test_programs.Programs.run_program
    expect = test_programs.Programs.expect

    def test_actions_as_values(self):
        self.expect('define double using (n) { answer: n * 2; } set f = double; set a = f(4); '
                    'set b = change_each([1, 2], with: double); set step = 10; '
                    'set c = change_each([1, 2], with: using (x): x + step); show("{a} {b} {c}");', "8 2, 4 11, 12")
        self.expect('define apply using (f, v) { answer: f(v); } set a = apply(using (x): x * x, v: 5); show(a);', "25")
        self.expect('set l = [3, 1, 2]; set a = keep_only(l, where: using (x): x is_more_than 1); '
                    'set b = sort_by(l, by: using (x): 0 - x); set c = combine(l, with: using (t, x): t + x); '
                    'show("{a} {b} {c}");', "3, 2 3, 2, 1 6")
        self.expect('set f = 5; f();', "not an action")
        self.expect('set f = using (x): x; f();', "Check the inputs")

    def test_sets_and_groups(self):
        self.expect('set s = unique_set([1, 2, 2]); add(3, to: s); add(1, to: s); remove(2, from: s); set n = count(s); '
                    'if (s contains 3) { show("{s} {n}"); }', "1, 3 2")
        self.expect('set a = unique_set([1, 2]); set b = items_in_both(a, second: [2, 3]); '
                    'set c = items_in_either(a, second: [3]); set d = items_only_in(a, without: [1]); show("{b} | {c} | {d}");',
                    "2 | 1, 2, 3 | 2")
        self.expect('set g = fixed_group([4, 5]); set first = g[1]; show(first); set g[1] = 9;', "4", "only change")
        self.expect('keep seen = unique_set(); add("a", to: seen); show(seen);', "a")

    def test_problem_kinds_and_afterwards(self):
        self.expect('try { fail("none left", kind: "stock"); } if_it_fails ("stock") { show("restock"); } '
                    'if_it_fails { show("other"); } afterwards { show("done"); }', "restock\ndone")
        self.expect('try { set x = 1 / 0; } if_it_fails ("stock") { } if_it_fails ("maths") { set k = problem_kind(); show(k); }', "maths")
        self.expect('try { try { fail("boom"); } if_it_fails ("stock") { } } if_it_fails { set m = problem_message(); show(m); }', "boom")
        self.expect('try { show("a"); } afterwards { show("b"); }', "a\nb")

    def test_changing_things_inside_things(self):
        self.expect('set grid = [[1, 2], [3, 4]]; set grid[2][1] = 9; show(grid[2]);', "9, 4")
        self.expect('thing Box using (items) { } set b = Box([1]); set b.items[1] = 7; add(8, to: b.items); show(b.items);', "7, 8")
        self.expect('set shop = {"a": {"b": 1}}; set shop["a"]["b"] = 2; show(shop["a"]["b"]);', "2")

    def test_long_text(self):
        self.expect('set n = "Ada"; show("""\nDear {n},\n"Hello".\n""");', 'Dear Ada,\n"Hello".')

    def test_values_given_one_at_a_time(self):
        self.expect('define counting { set n = 1; repeat { give: n; set n = n + 1; } } '
                    'for_each x in counting() { if (x is_more_than 3) { stop; } show(x); }', "1\n2\n3")
        self.expect('define counting { set n = 1; repeat { give: n; set n = n + 1; } } '
                    'set a = first_items(counting(), count: 3); show(a);', "1, 2, 3")

    def test_more_helpers(self):
        self.expect('check_that(1 is 1); try { check_that(no, message: "bad"); } if_it_fails ("check") { show("caught"); }', "caught")
        self.expect('set a = sine(90); set b = logarithm(8, base: 2); set c = bits_and(6, with: 3); '
                    'set d = merge_maps({"a": 1}, with: {"b": 2}); set e = count_of("a", in: "banana"); '
                    'set f = is_number("x"); show("{a} {b} {c} {d} {e} {f}");', "1 3 2 a: 1, b: 2 3 no")
        self.expect('make_folder("notes"); write_file("notes/a.txt", text: "x"); set l = list_files(inside: "notes"); show(l);', "a.txt")


class Pages(unittest.TestCase):
    setUp = test_websites.Websites.setUp
    write = test_websites.Websites.write
    start = test_websites.Websites.start
    new_browser = test_websites.Websites.new_browser
    get = test_websites.Websites.get
    click = test_websites.Websites.click

    def test_more_page_parts(self):
        folder = Path(self.folder.name)
        for name in ("a.mp4", "a.vtt", "a.png", "b.png"):
            (folder / name).write_bytes(b"x")
        self.start("""page home {
            page_direction("right_to_left"); hide_from_search();
            main_area { article_area { address_area { show("here"); } } search_area { show("s"); } }
            superscript_text("2"); subscript_text("3"); deleted_text("d"); inserted_text("i");
            underlined_text("u"); keyboard_text("k"); abbreviation("HN", meaning: "High Native"); time_text(today);
            link("Out", to: "https://example.com", new_tab: yes);
            table([["a", 1]], totals: ["Total", 1], row_headings: yes);
            video("a.mp4", description: "v", loop: yes, autoplay: yes, subtitles: "a.vtt", cover: "a.png");
            picture("a.png", description: "p", small: "b.png");
            reset_button("Clear"); off_button("Sold out");
        }""")
        page = self.get()
        for piece in ('dir="rtl"', "noindex", "<main ", "<article ", "<address ", "<search ", "<sup>", "<sub>", "<del>",
                      "<ins>", "<u>", "<kbd>", "<abbr ", "<time ", 'target="_blank"', "<tfoot>", 'scope="row"',
                      "<track ", " loop autoplay", "poster=", "<source media", 'type="reset"', "disabled>Sold out"):
            self.assertIn(piece, page)

    def test_box_starting_values_and_locks(self):
        self.start("""page home {
            set a = text_box("A", start: "Ada", at_most: 5);
            set b = number_box("B", start: 3, locked: yes);
            set c = checkbox("C", start: yes, off: yes);
            set d = drop_down("D", from: {"Fruit": ["fig", "date"], "Nut": ["kola"]}, start: "date");
            set e = hidden_box("x7");
            show("{a} {b} {c} {d} {e}");
            button("Go") { show("got {a} {b} {c} {d} {e}"); }
        }""")
        page = self.get()
        for piece in ('value="Ada" maxlength="5"', 'value="3" readonly', "checked disabled", '<optgroup label="Nut">',
                      "Ada 3 yes date x7"):
            self.assertIn(piece, page)
        after = self.click(page, box0="Bo", box1="99", box3="2", box4="x7")
        self.assertIn("got Bo 3 yes kola x7", after)

    def test_several_files(self):
        self.start("""page home { set f = files_box("Photos"); button("Send") { set n = count(f); show("sent {n}"); } }""")
        page = self.get()
        self.assertIn(" multiple required", page)
        fields = dict(re.findall(r'name="(token|version)" value="([^"]+)"', page))
        body = b""
        for name, value in [*fields.items(), ("button", "0")]:
            body += f'--XX\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
        for name in ("one.txt", "two.txt"):
            body += f'--XX\r\nContent-Disposition: form-data; name="box0"; filename="{name}"\r\n\r\nhi\r\n'.encode()
        request = urllib.request.Request(self.base + "/", body + b"--XX--\r\n",
                                         {"Content-Type": "multipart/form-data; boundary=XX"})
        with self.browser.open(request, timeout=10) as reply:
            self.assertIn("sent 2", reply.read().decode())
        self.assertEqual(len(list((Path(self.folder.name) / "uploads").iterdir())), 2)


class Live(unittest.TestCase):
    setUp = test_websites.Websites.setUp
    write = test_websites.Websites.write
    start = test_websites.Websites.start
    new_browser = test_websites.Websites.new_browser
    get = test_websites.Websites.get

    def until(self, text):
        for _ in range(100):
            page = self.get()
            if text in page:
                return page
            time.sleep(0.1)
        self.fail(f"the page never showed {text!r}")

    def test_saving_the_file_updates_the_page(self):
        self.start('page home { heading("First"); }')
        first = self.get()
        self.assertIn("/__version", first)
        version = self.get("/__version")
        self.write('theme("ocean"); page home { heading("Second"); }')
        self.assertIn("#05688a", self.until("Second"))
        self.assertNotEqual(self.get("/__version"), version)
        self.write('page home { heading(nope); }')
        self.until("There is a mistake in the code")
        self.write('page home { heading("Third"); }')
        self.assertNotIn("#05688a", self.until("Third"))


class Tools(unittest.TestCase):
    setUp = test_programs.Programs.setUp
    run_program = test_programs.Programs.run_program
    expect = test_programs.Programs.expect

    def hn(self, *arguments):
        root = Path(__file__).resolve().parent.parent
        done = subprocess.run([sys.executable, "-m", "highnative", *arguments], cwd=self.folder.name,
                              env={**os.environ, "PYTHONPATH": str(root)}, capture_output=True, text=True, timeout=30)
        return done.returncode, done.stdout

    def test_running_tests(self):
        path = Path(self.folder.name) / "a.hn"
        path.write_text('keep n = 1; define test_good { set outside n = 5; check_that(n is 5); } '
                        'define test_bad { check_that(1 is 2, message: "nope"); }', encoding="utf-8")
        code, output = self.hn("--test", str(path))
        self.assertEqual(code, 1)
        for piece in ("Passed: test_good", "Failed: test_bad", "nope", "1 passed, 1 failed."):
            self.assertIn(piece, output)
        self.assertFalse(path.with_suffix(".kept.json").exists())

    def test_installing_a_library(self):
        source = Path(self.folder.name) / "made" / "greetings"
        source.mkdir(parents=True)
        (source / "greetings.hn").write_text('define greet using (name) { answer: "Hi {name}"; }', encoding="utf-8")
        code, output = self.hn("--install", str(source))
        self.assertEqual(code, 0, output)
        self.assertIn("already installed", self.hn("--install", str(source))[1])
        self.assertIn("https://", self.hn("--install", "ftp://x/y")[1])
        self.expect('get from greetings; set m = greet("Ada"); show(m);', "Hi Ada")


if __name__ == "__main__":
    unittest.main()
