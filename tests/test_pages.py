"""Tabs, popups, drawing, forms, wide cells, uploads and pages made from data."""

import re
import unittest
import urllib.request

import test_websites


class Pages(unittest.TestCase):
    setUp = test_websites.Websites.setUp
    write = test_websites.Websites.write
    start = test_websites.Websites.start
    new_browser = test_websites.Websites.new_browser
    get = test_websites.Websites.get
    click = test_websites.Websites.click

    def test_new_parts(self):
        self.start('''page home {
            sentence { show("Read "); strong_text("this"); }
            tabs { tab("One") { show("1"); } tab("Two") { show("2"); } }
            popup("More") { show("Hidden"); }
            drawing(100, height: 50) { draw_circle(10, y: 10, radius: 5); draw_text("Hi", x: 20, y: 20, colour: "red"); }
            table([[wide_cell("All", across: 2)], ["a", "b"]]);
            bullet_list(["a", ["b"]]); numbered_list(["c", ["d"]]);
            link("Post", to: post("A B"));
            form_area { set n = text_box("Name"); button("Go") { show("Hi {n}"); } }
        }
        page post using (title) { heading(title); button("Back") { go_to(home); } }''')
        page = self.get()
        for piece in ('class="sentence"', 'name="tabs1"', "popovertarget", "<circle", "<text", 'colspan="2"',
                      "<li>a<ul><li>b</li></ul></li>", "<li>c<ol>", 'href="/post/A%20B"', 'form="form1"',
                      '<form id="form1"'):
            self.assertIn(piece, page)
        self.assertIn("<h1>A B</h1>", self.get("/post/A%20B"))
        self.assertIn("Hi Ada", self.click(page, box0="Ada"))

    def test_upload(self):
        self.start('''page home {
            set f = file_box("File");
            button("Send") { set t = read_file(f); show(t); }
        }''')
        page = self.get()
        fields = dict(re.findall(r'name="(token|version)" value="([^"]+)"', page))
        edge = "XyZ"
        body = "".join(f'--{edge}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'
                       for k, v in {**fields, "button": "0"}.items())
        body += (f'--{edge}\r\nContent-Disposition: form-data; name="box0"; filename="../note.txt"\r\n'
                 f'Content-Type: text/plain\r\n\r\nuploaded words\r\n--{edge}--\r\n')
        request = urllib.request.Request(self.base + "/", body.encode(),
                                         {"Content-Type": f"multipart/form-data; boundary={edge}"})
        with self.browser.open(request, timeout=10) as reply:
            self.assertIn("uploaded words", reply.read().decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
