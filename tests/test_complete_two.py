"""Things built on things, more text, list and file actions, and more page parts."""

import unittest
from pathlib import Path

import test_programs
import test_websites


class Programs(unittest.TestCase):
    setUp = test_programs.Programs.setUp
    run_program = test_programs.Programs.run_program
    expect = test_programs.Programs.expect

    def test_things_built_on_things(self):
        self.expect('thing Car using (make, colour = "red") { define kind_of { answer: "car"; } '
                    'define name_it { answer: this.make; } } '
                    'thing Van from Car using (load) { define kind_of { answer: "van"; } } '
                    'set v = Van("VW", load: 5); set k = v.kind_of(); set n = v.name_it(); show("{k} {n}");', "van VW")

    def test_inherited_mistake_is_reported_once(self):
        output = self.run_program('thing Car using (make) { define bad { show(nope); } } '
                                  'thing Van from Car { } thing Bus from Van { } set v = Van("x");')
        self.assertEqual(str(output).count("I don't know what"), 1, output)

    def test_more_actions(self):
        self.expect('set l = [1, 3]; insert_item(l, place: 2, item: 2); set gone = remove_at(l, place: 1); '
                    'set a = format_number(1234.5, places: 2); set b = whole_divide(7, by: 2); '
                    'set c = unique_items([1, 1, 2]); show("{l} {gone} {a} {b} {c}");', "2, 3 1 1,234.50 3 1, 2")
        self.expect('write_csv("a.csv", rows: [["x", "y,z"]]); set r = read_csv("a.csv"); set f = r[1]; '
                    'show(f[2]); delete_file("a.csv"); set e = file_exists("a.csv"); show(e);', "y,z", "no")


class Pages(unittest.TestCase):
    setUp = test_websites.Websites.setUp
    write = test_websites.Websites.write
    start = test_websites.Websites.start
    new_browser = test_websites.Websites.new_browser
    get = test_websites.Websites.get
    click = test_websites.Websites.click

    def test_more_parts(self):
        (Path(self.folder.name) / "a.txt").write_text("hello")
        self.start('''page home {
            italic_text("i"); highlighted_text("h"); line_break(); definition_list({"Tea": "Hot"});
            meter(2, out_of: 5); download_link("Get", file: "a.txt");
            table([[wide_cell("A", down: 2), "b"], ["c"]], caption: "Cap");
            set w = web_address_box("Site", optional: yes); set p = phone_box("Phone", optional: yes);
            set t = text_box("Town", optional: yes, suggestions: ["Lagos"]);
            set picks = check_list("Pick", from: ["a", "b", "c"]);
            button("Go") { show("got {picks}"); }
        }''')
        page = self.get()
        for piece in ("<em>", "<mark>", "<br>", "<dl>", "<meter", 'href="/downloads/a.txt"', 'rowspan="2"',
                      "<caption>Cap", 'type="url"', 'type="tel"', "<datalist"):
            self.assertIn(piece, page)
        self.assertEqual(self.get("/downloads/a.txt"), "hello")
        self.assertIn("got a, c", self.click(page, box0="", box1="", box2="", box3_0="on", box3_2="on"))


if __name__ == "__main__":
    unittest.main()
