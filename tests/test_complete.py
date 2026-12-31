"""Loops, the everyday toolkit and the page parts."""

import unittest
from pathlib import Path

import test_programs
import test_websites


class Toolkit(unittest.TestCase):
    setUp = test_programs.Programs.setUp
    run_program = test_programs.Programs.run_program
    expect = test_programs.Programs.expect

    def test_loops(self):
        self.expect("set n = 0; while (n is_less_than 5) { set n = n + 1; if (n is 2) { skip; } "
                    "if (n is 4) { stop; } show(n); } for_each i in numbers(from: 1, to: 3) "
                    '{ if (i is 2) { stop; } show("item {i}"); }', "1\n3\nitem 1\n")

    def test_maths_text_and_lists(self):
        self.expect('set a = remainder(7, by: 3); set b = round_number(2.567, places: 1); '
                    'set c = power(2, to: 10); set d = sum_of([$1, $2]); set e = largest([3, 9, 2]); '
                    'set f = join_text(split_text("a b", by: " "), by: "-"); '
                    'set g = replace_text("cat", find: "c", with: "h"); '
                    'set h = part_of([1, 2, 3, 4], from: 2, to: 3); set i = position_of("b", in: ["a", "b"]); '
                    'show("{a} {b} {c} {d} {e} {f} {g} {h} {i}");', "1 2.6 1024 $3 9 a-b hat 2, 3 2")

    def test_files_and_problems(self):
        self.expect('write_file("notes.txt", text: "hi"); add_to_file("notes.txt", text: " there"); '
                    'set t = read_file("notes.txt"); show(t);', "hi there")
        self.expect('try { write_file("main.hn", text: "x"); } if_it_fails { set why = problem_message(); show(why); }',
                    "only write data files")
        self.expect('try { set t = read_file("../x.txt"); } if_it_fails { show("kept out"); } '
                    'try { fail("No stock."); } if_it_fails { set why = problem_message(); show(why); }',
                    "kept out", "No stock.")
        self.expect('set m = from_json(to_json({"a": [1, 2]})); show(m["a"]);', "1, 2")


class PageParts(unittest.TestCase):
    setUp = test_websites.Websites.setUp
    write = test_websites.Websites.write
    start = test_websites.Websites.start
    new_browser = test_websites.Websites.new_browser
    get = test_websites.Websites.get
    click = test_websites.Websites.click

    def test_parts_and_boxes(self):
        (Path(self.folder.name) / "clip.mp4").write_bytes(b"x")
        self.start('''page home {
            page_title("Parts");
            header { subheading("Sub"); small_heading("Small"); }
            sidebar { quote("Nice", by: "Ada"); code_block("x < 1"); divider(); }
            numbered_list(["a"]); progress_bar(1, out_of: 4); video("clip.mp4", description: "Clip");
            link("Out", to: "https://example.com"); fold_out("More") { strong_text("Hidden"); }
            set a = long_text_box("Message", optional: yes); set b = email_box("Email");
            set c = date_box("Day"); set d = slider("Size", from: 1, to: 5);
            button("Send") { show("{b} {c} {d} [{a}]"); }
            footer { small_text("Bye"); }
        }''')
        page = self.get()
        for piece in ("<title>Parts</title>", "<h2>Sub</h2>", "<h3>Small</h3>", "<aside", "<blockquote>",
                      "x &lt; 1", "<hr>", "<ol>", "<progress", "<video", 'href="https://example.com"',
                      "<details>", "<textarea", 'type="email"', 'type="range"', "<footer"):
            self.assertIn(piece, page)
        after = self.click(page, box0="", box1="a@b.co", box2="2027-03-05", box3="4")
        self.assertIn("a@b.co 5 March 2027 4 []", after)

    def test_picture_links_language_and_icon(self):
        (Path(self.folder.name) / "a.png").write_bytes(b"x")
        self.start('''page home {
            page_language("fr"); page_icon("a.png");
            picture("a.png", description: "Menu", to: menu);
            picture("a.png", description: "Out", to: "https://example.com");
            picture("a.png", description: "Plain");
        }
        page menu { show("Menu"); }''')
        page = self.get()
        for piece in ('<html lang="fr">', '<link rel="icon" href="/pictures/a.png">',
                      '<a href="/menu"><img', '<a href="https://example.com"><img', 'alt="Plain">'):
            self.assertIn(piece, page)


if __name__ == "__main__":
    unittest.main()
