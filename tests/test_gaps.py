"""Signs on your own things, Python's library and desktop windows."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from highnative import runtime as rt
from highnative import window
from highnative.__main__ import translate

ROOT = Path(__file__).resolve().parent.parent


def run(program):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "more.hn"
        path.write_text(program, encoding="utf-8")
        done = subprocess.run([sys.executable, str(ROOT / "hn.py"), str(path)], capture_output=True,
                              text=True, encoding="utf-8", timeout=60)
    return done.stdout + done.stderr


GAME = """set ticks = 0;
define tick {
    set outside ticks = ticks + 1;
    window_clear();
    window_circle(ticks * 10, y: 20, radius: 5, colour: "red");
    if (ticks is 3) { window_close(); }
}
window_open("Game", width: 200, height: 100);
set label = window_label("Score");
window_set(label, text: "Score: 1");
window_every(0.01, does: tick);
window_show();
show(ticks);
"""


def windows_work():
    try:
        import tkinter
        tkinter.Tk().destroy()
    except Exception:
        return False
    return True


class Gaps(unittest.TestCase):
    def test_signs_and_python(self):
        said = run("""thing Score using (points) {
    define plus using (other) { set total = this.points + other.points; answer: Score(total); }
    define equals using (other) { answer: this.points is other.points; }
    define less_than using (other) { answer: this.points is_less_than other.points; }
}
set a = Score(2);
set b = Score(3);
set c = a + b;
show(c.points);
show(a is b);
show(b is_more_than a);
show(a is_at_least b);
show(a is nothing);
show(use_python("math.gcd", inputs: [12, 18]));
show(use_python("statistics.median", inputs: [[3, 1, 2]]));
""")
        self.assertEqual(said.split(), ["5", "no", "yes", "no", "no", "6", "2"], said)

    def test_window_program_has_no_mistakes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "game.hn"
            path.write_text(GAME, encoding="utf-8")
            self.assertIsNone(translate(path)[2])

    @unittest.skipUnless(windows_work(), "no tkinter or no screen")
    def test_window(self):
        said = run(GAME)
        self.assertEqual(said.split(), ["3"], said)

    @unittest.skipUnless(windows_work(), "no tkinter or no screen")
    def test_buttons_boxes_and_the_close_button(self):
        pressed = []
        window.window_open("Form")
        try:
            box = window.window_box("Name")
            window.window_set(box, "Ada")
            self.assertEqual(window.window_value(box), "Ada")
            window.window_button("Go", lambda: pressed.append(True)).invoke()
            self.assertEqual(pressed, [True])
            with self.assertRaises(rt.Failure):
                window.window_circle("a", 1, 1)
            root = window._window[1]
            root.after(10, lambda: root.tk.call(root.protocol("WM_DELETE_WINDOW")))
            window.window_show()    # returns once the close button is used
            self.assertIsNone(window._window)
        finally:
            window.window_close()


if __name__ == "__main__":
    unittest.main()
