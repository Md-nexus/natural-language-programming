"""The guides must keep up with the language: every action is in them and every example is right."""

import re
import tempfile
import unittest
from pathlib import Path

from highnative.__main__ import translate
from highnative.compiler import BUILT_INS
from highnative.parser import KEYWORDS

DOCS = Path(__file__).resolve().parent.parent / "docs"


class Guides(unittest.TestCase):
    def test_every_action_is_documented(self):
        for guide in ("AI.md", "REFERENCE.md"):
            text = (DOCS / guide).read_text(encoding="utf-8")
            missing = [name for name in BUILT_INS if f"{name}(" not in text]
            self.assertEqual(missing, [], guide)

    def test_every_reserved_word_is_listed_for_models(self):
        text = (DOCS / "AI.md").read_text(encoding="utf-8")
        listed = text.split("## Words you cannot use as names")[1].split("`")[1].split()
        self.assertEqual(set(KEYWORDS) - set(listed), set())

    def test_every_example_has_no_mistakes(self):
        for guide in ("AI.md", "LEARN.md", "ADVANCED.md", "COOKBOOK.md", "BUILD_A_CAR_SITE.md", "BUILD_A_MARKET.md"):
            blocks = re.findall(r"^```hn\n(.*?)^```", (DOCS / guide).read_text(encoding="utf-8"), re.M | re.S)
            self.assertTrue(blocks)
            for number, block in enumerate(blocks, 1):
                with tempfile.TemporaryDirectory() as folder:
                    path = Path(folder) / "example.hn"
                    path.write_text(block, encoding="utf-8")
                    with self.subTest(guide=guide, example=number):
                        self.assertIsNone(translate(path)[2])
