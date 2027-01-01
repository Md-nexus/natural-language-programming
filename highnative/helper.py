"""The writing helper: the words, shapes and colours that the shell, the editor and the playground share.

It never guesses punctuation. Each word that has a shape gets that one fixed shape (rulebook, "Writing helper")."""

import re

from .compiler import BUILT_INS, NO_ANSWER
from .parser import KEYWORDS
from .style import CSS, EVERYDAY

# "|" is where writing goes on.
SHAPES = {
    "if": "if (|) {\n    \n}",
    "or_if": "or_if (|) {\n    \n}",
    "otherwise": "otherwise {\n    |\n}",
    "while": "while (|) {\n    \n}",
    "repeat": "repeat | times {\n    \n}",
    "for_each": "for_each | in  {\n    \n}",
    "define": "define | {\n    \n}",
    "thing": "thing | {\n    \n}",
    "try": "try {\n    |\n}\nif_it_fails {\n    \n}",
    "if_it_fails": "if_it_fails {\n    |\n}",
    "afterwards": "afterwards {\n    |\n}",
    "together": "together {\n    |\n}",
    "set": "set | = ;",
    "keep": "keep | = ;    // this starting value is used only the first time",
    "keep_for_visitor": "keep_for_visitor | = ;    // this starting value is used only on the first visit",
    "get": "get | from ;",
    "answer": "answer: |;",
    "give": "give: |;",
    "stop": "stop;|",
    "skip": "skip;|",
    "page": "page | {\n    \n}",
    "section": "section | {\n    \n}",
    "style": "style | {\n    \n}",
    "movement": "movement | {\n    start {  }\n    end {  }\n}",
    "button": 'button("|") {\n    \n}',
    "popup": 'popup("|") {\n    \n}',
    "tab": 'tab("|") {\n    \n}',
    "fold_out": 'fold_out("|") {\n    \n}',
    "drawing": "drawing(|, height: 200) {\n    \n}",
}
for _box in ("columns", "card", "top_menu", "header", "footer", "sidebar", "sentence", "tabs",
             "form_area", "article_area", "main_area", "search_area", "address_area"):
    SHAPES[_box] = _box + " {\n    |\n}"

# Actions whose first input is nearly always written out as text.
_TEXT_FIRST = {"ask", "ask_secret", "ask_number", "ask_whole_number", "ask_choice", "confirm",
               "heading", "subheading", "small_heading", "link", "picture", "text_box"}

# Rulebook: inside for_each, "show" also fills in the numbered line and explains it.
NUMBERED = 'show("{position}. {ITEM}");    // position is the item\'s number. For no number, write show(ITEM);|'

# High Native's own style settings, beside the everyday words and the CSS names.
STYLE_WORDS = ("size", "place", "gradient", "shadow", "shape", "frosted", "smooth", "appear", "move", "lasting",
               "repeating", "bold", "rounded", "font", "font_file", "most_lines", "content")

# [kind, pattern]; the first that matches wins. Written so Python and JavaScript both read them.
COLOURS = [
    ["comment", r"//[^\n]*"],
    ["text", r'"""[\s\S]*?(?:"""|$)|"(?:\\.|[^"\\\n])*"?'],
    ["number", r"(?:[$€£¥₦₵₹₩])?\b\d+(?:\.\d+)?\b"],
    ["word", r"[^\W\d]\w*|[A-Za-z_]\w*"],
]
ANSI = {"keyword": "34", "action": "32", "text": "33", "number": "35", "comment": "90"}


def actions():
    return {name: name + ('("|")' if name in _TEXT_FIRST else "(|)")
            for name in BUILT_INS if name not in SHAPES}


def words():
    """What the editor needs, as plain data."""
    return {"keywords": sorted(set(KEYWORDS)), "actions": actions(), "shapes": SHAPES,
            "numbered": NUMBERED, "colours": COLOURS,
            "inputs": {name: list(inputs) for name, (inputs, _) in BUILT_INS.items()}, "silent": sorted(NO_ANSWER),
            "styles": sorted({*EVERYDAY, *EVERYDAY.values(), *STYLE_WORDS, *(name.replace("-", "_") for name in CSS)} - {"background_color", "color"})}


def kind_of(word):
    return "keyword" if word in KEYWORDS else "action" if word in BUILT_INS else None


def colour(code):
    """The code with terminal colours."""
    def paint(found):
        kind = COLOURS[found.lastindex - 1][0]
        if kind == "word":
            kind = kind_of(found[0])
        return f"\x1b[{ANSI[kind]}m{found[0]}\x1b[0m" if kind else found[0]
    return re.sub("|".join(f"({pattern})" for _, pattern in COLOURS), paint, code)
