"""The writing helper, the shell and the editor."""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from highnative import editor, helper
from highnative.parser import parse

ROOT = Path(__file__).resolve().parent.parent


class Shapes(unittest.TestCase):
    def test_every_shape_is_the_right_shape(self):
        fill = {"if": "yes", "while": "no", "repeat": "2", "for_each": "item", "set": "x", "keep": "x",
                "keep_for_visitor": "x", "get": "name", "define": "go", "thing": "Cat", "page": "home",
                "section": "news", "style": "text", "movement": "wiggle", "drawing": "300", "answer": "1", "give": "1"}
        after = {"or_if": "if (yes) { }\n", "otherwise": "if (yes) { }\n", "if_it_fails": "try { }\n", "afterwards": "try { }\n"}
        for word, shape in helper.SHAPES.items():
            inside_block = re.search(r"\n\s*\|\n|;\|$", shape)          # the cursor waits for whole instructions
            code = shape.replace("|", "" if inside_block else fill.get(word, "x"))
            code = code.replace(" = ;", " = 1;").replace("from ;", "from other;").replace("in  {", "in [1] {")
            with self.subTest(word):
                parse(after.get(word, "") + code, Path("shape.hn"))

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_typing(self):
        script = """const hn = require(process.argv[1]); const words = JSON.parse(require("fs").readFileSync(0));
        const type = (text, key) => { const made = hn.expand(text, text.length, key, words);
          return made && text.slice(0, made.from) + made.insert.slice(0, made.cursor - made.from) + "|" + made.insert.slice(made.cursor - made.from); };
        console.log(JSON.stringify([type("if", " "), type("    if", " "), type('show("if', " "), type("set x = if", " "),
          type("show", " "), type("show", "("), type('set n = ask', "Tab"), type("for_each task in tasks {\\n    show", "("),
          hn.finish("set total = 1; show(tot", 23, words).found, hn.colour('if "<b>" // x', words), hn.groups("if (a and b or c) { }", 15), hn.groups('if (a is "and or") { }', 8),
          hn.groups("while ((a or b) and c) { }", 20), type("keep", " ")]));"""
        done = subprocess.run(["node", "-e", script, str(ROOT / "highnative" / "editor" / "helper.js")],
                              input=json.dumps(helper.words()), capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(done.returncode, 0, done.stderr)
        first, indented, in_text, in_value, spaced, shown, asked, numbered, found, painted, mixed, in_words, grouped, kept = json.loads(done.stdout)
        self.assertEqual(first, "if (|) {\n    \n}")
        self.assertEqual(indented, "    if (|) {\n        \n    }")
        self.assertEqual([in_text, in_value, spaced], [None, None, None])
        self.assertEqual(shown, "show(|);")
        self.assertEqual(asked, 'set n = ask("|")')
        self.assertIn('show("{position}. {task}");    // position', numbered)
        self.assertEqual(found, ["total"])
        self.assertIn('<span class="hn-keyword">if</span>', painted)
        self.assertIn("&lt;b&gt;", painted)
        self.assertEqual([c["insert"] for c in mixed["choices"]], ["(a and b) or c", "a and (b or c)"])
        self.assertEqual([in_words, grouped], [None, None])
        self.assertIn("only the first time", kept)


    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_suggestion_list(self):
        script = """const hn = require(process.argv[1]); const words = JSON.parse(require("fs").readFileSync(0));
        const first = (text, asked) => { const at = text.indexOf("^");
          return hn.complete(text.slice(0, at) + text.slice(at + 1), at, words, asked)?.items[0].insert ?? null; };
        console.log(JSON.stringify([first("set name = as^;"), first("set name = 1;\\nshow(na^);"), first("set name = 1;\\nshow(^);", true),
          first('set name = 1;\\nshow("Hi {na^}");'), first("define greet using (person) {\\n    show(per^);\\n}"),
          first("define greet using (person) { }\\nshow(per^);"), first('ask("Age?", at_l^);'), first("if (x i^)")]));"""
        done = subprocess.run(["node", "-e", script, str(ROOT / "highnative" / "editor" / "helper.js")],
                              input=json.dumps(helper.words()), capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout),
                         ['ask("")', "name", "name", "name", "person", None, "at_least: ", "is"])

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_grey_text(self):
        script = """const hn = require(process.argv[1]); const words = JSON.parse(require("fs").readFileSync(0));
        const offer = (text) => hn.suggest(text, text.length, words)?.insert ?? null;
        console.log(JSON.stringify([offer("pa"), offer("set total = 1;\\nshow(to"), offer("// pa"), offer('"pa'),
          offer("set co"), offer("style a {\\n    pa"), hn.suggest("pa x", 2, words)]));"""
        done = subprocess.run(["node", "-e", script, str(ROOT / "highnative" / "editor" / "helper.js")],
                              input=json.dumps(helper.words()), capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout), ["page  {\n    \n}", "total", None, None, None, "padding: ", None])


    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_ask_after_equals_and_own_name_inside_show(self):
        script = ("const HN=require(process.argv[1]),w=JSON.parse(process.argv[2]);"
                  "console.log(JSON.stringify(['set name = as|;','set name = |;','set name = ask(\"Name?\");\\nshow(n|);']"
                  ".map(t=>HN.complete(t.replace('|',''),t.indexOf('|'),w,true).items[0].label)))")
        done = subprocess.run(["node", "-e", script, str(ROOT / "highnative" / "editor" / "helper.js"),
                               json.dumps(helper.words())], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(done.stdout), ["ask", "ask", "name"])

class Shell(unittest.TestCase):
    def shell(self, typed):
        with tempfile.TemporaryDirectory() as folder:
            done = subprocess.run([sys.executable, "-m", "highnative", "--shell"], input=typed, cwd=folder,
                                  env={**__import__("os").environ, "PYTHONPATH": str(ROOT)},
                                  capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def test_names_stay_and_nothing_runs_twice(self):
        said = self.shell('show("once");\nset x = 2;\nset x = x + 3;\nshow(x);\n'
                          'define twice using (n) {\n    answer: n * 2;\n}\nshow(twice(x));\n'
                          'define twice using (n) { answer: n * 3; }\nshow(twice(x));\n'
                          'if (x is 5) {\n    show("five");\n}\notherwise {\n    show("other");\n}\n\nexit\n')
        self.assertEqual(said.count("once"), 1)
        for piece in ("5\n", "10\n", "15\n", "five"):
            self.assertIn(piece, said)

    def test_mistakes_do_not_end_it(self):
        said = self.shell('set a = 1;\nshow(nope);\nshow(a / 0);\nif\nshow(a + 40);\nexit\n')
        self.assertIn("Line 1:", said)
        self.assertNotIn("Line 2:", said)
        self.assertIn("if () {", said)
        self.assertIn("41", said)


class Stopping(unittest.TestCase):
    def test_stop_closes_the_program_and_its_pipes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.hn"
            path.write_text("while (yes) { wait(1); }", encoding="utf-8")
            run = editor.Run(path, "run")
            run.stop()
            run.stop()                                                  # twice is harmless
            self.assertIsNotNone(run.process.poll())
            self.assertFalse(run.reader.is_alive())
            self.assertTrue(run.process.stdin.closed and run.process.stdout.closed)


class Editor(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        made, address = editor.server(self.folder, "a.hn")
        threading.Thread(target=made.serve_forever, daemon=True).start()
        self.addCleanup(made.server_close)
        self.addCleanup(made.shutdown)
        self.addCleanup(made.stop_run)
        self.base, self.key = address.split("/?key=")

    def post(self, what, key=None, **body):
        request = urllib.request.Request(self.base + what, json.dumps(body).encode(),
                                         {"X-HN-Key": self.key if key is None else key})
        with urllib.request.urlopen(request, timeout=10) as reply:
            return json.load(reply)

    def wait_for(self, piece):
        said, end = "", time.time() + 30
        while piece not in said and time.time() < end:
            said = self.post("/output", start=0)["text"]
            time.sleep(0.1)
        self.assertIn(piece, said)

    def test_save_run_answer_and_stop(self):
        self.post("/run", name="a.hn", text='set n = ask("Name? "); show("Hi {n}");', mode="run")
        self.wait_for("Name? ")
        self.post("/input", line="Ada")
        self.wait_for("Hi Ada")
        self.assertIn("ask", self.post("/open", name="a.hn")["text"])
        self.assertEqual(self.post("/files")["files"], ["a.hn"])
        self.post("/run", name="a.hn", text="while (yes) { wait(1); }", mode="run")
        self.post("/stop")
        self.assertFalse(self.post("/output", start=0)["running"])

    def test_others_are_kept_out(self):
        for wrong in (dict(key="guess"), dict(name="../x.hn"), dict(name="x.py")):
            with self.subTest(wrong), self.assertRaises(urllib.error.HTTPError):
                self.post("/save", wrong.get("key"), name=wrong.get("name", "a.hn"), text="x")
        with self.assertRaises(urllib.error.HTTPError):
            urllib.request.urlopen(self.base + "/", timeout=10)     # the key is needed to see the page
        self.assertEqual(list(self.folder.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
