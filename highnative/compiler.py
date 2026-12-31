"""Checks a program, then translates it to Python."""

import ast
import re
from pathlib import Path
from urllib.parse import quote

from lark import Token, Tree

from . import style, web
from .errors import Problem, did_you_mean
from .kinds import Checker
from .parser import parse

# name: (inputs in order, inputs that must be given)
BUILT_INS = {
    "show": (["value"], 1),
    "make_currency": (["letters"], 1),
    "ask": (["question", "at_least", "at_most"], 1),
    "ask_secret": (["question", "at_least", "at_most"], 1),
    "ask_number": (["question", "at_least", "at_most"], 1),
    "ask_whole_number": (["question", "at_least", "at_most"], 1),
    "ask_choice": (["question", "from"], 2),
    "confirm": (["question"], 1),
    "add": (["value", "to"], 2),
    "remove": (["value", "from"], 2),
    "protect": (["password"], 1),
    "matches": (["password", "against"], 2),
    "lowercase": (["text"], 1),
    "trim_spaces": (["text"], 1),
    "count": (["value"], 1),
    "count_characters": (["text"], 1),
    "sort_a_to_z": (["list"], 1),
    "sort_z_to_a": (["list"], 1),
    "sort_low_to_high": (["list"], 1),
    "sort_high_to_low": (["list"], 1),
    "end_program": ([], 0),
    "random_number": (["from", "to"], 2),
    "random_choice": (["from"], 1),
    "date": (["text"], 1),
    "heading": (["text"], 1),
    "picture": (["file", "description", "to", "caption"], 2),
    "link": (["text", "to"], 2),
    "text_box": (["label"], 1),
    "go_to": (["to"], 1),
    "drop_down": (["label", "from"], 2),
    "theme": (["name"], 1),
    "use_file": (["file"], 1),
    "bullet_list": (["items"], 1),
    "table": (["rows", "headings", "caption"], 1),
    "radio_buttons": (["label", "from"], 2),
    "checkbox": (["label"], 1),
    "number_box": (["label", "at_least", "at_most"], 1),
}
# name: (inputs in order, how many must be given)
LIBRARY = {
    "use_python": (["name", "inputs"], 1),
    "sign_up": (["name", "password"], 2), "sign_in": (["name", "password"], 2), "sign_out": ([], 0),
    "signed_in_name": ([], 0), "send_email": (["to", "subject", "text"], 3),
    "change_password": (["old", "new_password"], 2), "delete_account": (["password"], 1),
    "send_reset_code": (["name"], 1), "reset_password": (["name", "code", "new_password"], 3),
    "box_shape": (["x", "y", "z", "width", "height", "depth", "colour", "glows"], 6),
    "curve_shape": (["slices", "colour", "finish", "arches"], 2), "colour_grid": (["colours", "chosen"], 1),
    "wheel_shape": (["x", "y", "z", "radius", "width", "colour", "spokes"], 5), "show_3d": (["shapes", "description", "on_scroll", "look", "behind_page"], 2),
    "start_payment": (["amount", "currency", "email"], 3), "take_payment": (["reference"], 1),
    "go_to_website": (["address"], 1), "address_value": (["name"], 1),
    "window_open": (["title", "width", "height"], 1), "window_label": (["text"], 1),
    "window_button": (["label", "does"], 2), "window_box": (["label"], 1), "window_value": (["box"], 1),
    "window_set": (["part", "text"], 2), "window_circle": (["x", "y", "radius", "colour"], 3),
    "window_rectangle": (["x", "y", "width", "height", "colour"], 4),
    "window_line": (["x", "y", "to_x", "to_y", "colour"], 4), "window_text": (["text", "x", "y", "colour"], 3),
    "window_clear": ([], 0), "window_on_key": (["does"], 1), "window_on_click": (["does"], 1),
    "window_every": (["seconds", "does"], 2), "window_show": ([], 0), "window_close": ([], 0),
    "remainder": (["number", "by"], 2), "round_number": (["number", "places"], 1),
    "round_down": (["number"], 1), "round_up": (["number"], 1), "absolute": (["number"], 1),
    "square_root": (["number"], 1), "power": (["number", "to"], 2),
    "sum_of": (["items"], 1), "largest": (["items"], 1), "smallest": (["items"], 1),
    "uppercase": (["text"], 1), "capitalise": (["text"], 1), "split_text": (["text", "by"], 2),
    "join_text": (["items", "by"], 2), "replace_text": (["text", "find", "with"], 3),
    "starts_with": (["text", "start"], 2), "ends_with": (["text", "end"], 2),
    "to_text": (["value"], 1), "to_number": (["text"], 1),
    "numbers": (["from", "to"], 2), "part_of": (["value", "from", "to"], 3),
    "position_of": (["item", "in"], 2), "reverse": (["items"], 1), "copy_of": (["value"], 1),
    "keys_of": (["map"], 1), "values_of": (["map"], 1),
    "read_file": (["name"], 1), "write_file": (["name", "text"], 2), "add_to_file": (["name", "text"], 2),
    "file_exists": (["name"], 1), "to_json": (["value"], 1), "from_json": (["text"], 1),
    "get_web": (["address", "headers"], 1), "send_web": (["address", "data", "headers"], 2),
    "wait": (["seconds"], 1), "fail": (["message", "kind"], 1), "problem_message": ([], 0), "problem_kind": ([], 0),
    "change_each": (["items", "with"], 2), "keep_only": (["items", "where"], 2), "find_first": (["items", "where"], 2),
    "combine": (["items", "with", "start"], 2), "sort_by": (["items", "by"], 2), "first_items": (["items", "count"], 2),
    "unique_set": (["items"], 0), "fixed_group": (["items"], 1), "items_in_both": (["first", "second"], 2),
    "items_in_either": (["first", "second"], 2), "items_only_in": (["first", "without"], 2),
    "check_that": (["condition", "message"], 1), "logarithm": (["number", "base"], 1),
    "sine": (["degrees"], 1), "cosine": (["degrees"], 1), "tangent": (["degrees"], 1), "pi": ([], 0),
    "bits_and": (["number", "with"], 2), "bits_or": (["number", "with"], 2), "bits_one_only": (["number", "with"], 2),
    "shift_left": (["number", "by"], 2), "shift_right": (["number", "by"], 2),
    "merge_maps": (["first", "with"], 2), "pair_up": (["first", "with"], 2), "count_of": (["item", "in"], 2),
    "is_number": (["text"], 1), "make_folder": (["name"], 1),
    "find_pattern": (["text", "pattern"], 2), "has_pattern": (["text", "pattern"], 2),
    "replace_pattern": (["text", "pattern", "with"], 3),
    "time_in": (["zone"], 1), "make_time": (["text", "zone"], 1), "in_zone": (["time", "zone"], 2),
    "run_program": (["name", "inputs"], 1), "program_inputs": ([], 0),
    "run_sql": (["file", "command", "values"], 2),
    "format_number": (["number", "places"], 2), "pad_text": (["text", "to"], 2), "lines_of": (["text"], 1),
    "insert_item": (["items", "place", "item"], 3), "remove_at": (["items", "place"], 2),
    "whole_divide": (["number", "by"], 2), "unique_items": (["items"], 1),
    "list_files": (["inside"], 0), "delete_file": (["name"], 1), "read_csv": (["name"], 1),
    "write_csv": (["name", "rows"], 2), "environment_value": (["name"], 1),
}
PAGE_PARTS = {
    "subheading": (["text"], 1), "small_heading": (["text"], 1), "strong_text": (["text"], 1),
    "small_text": (["text"], 1), "quote": (["text", "by"], 1), "code_block": (["text"], 1),
    "divider": ([], 0), "numbered_list": (["items"], 1), "progress_bar": (["value", "out_of"], 2),
    "video": (["file", "description"], 2), "audio": (["file", "description"], 2),
    "embed": (["address", "title"], 2), "page_title": (["text"], 1), "page_description": (["text"], 1),
    "page_language": (["code"], 1), "page_icon": (["file"], 1),
    "long_text_box": (["label", "optional"], 1), "email_box": (["label", "optional"], 1),
    "password_box": (["label", "optional"], 1), "date_box": (["label", "optional"], 1),
    "time_box": (["label", "optional"], 1), "colour_box": (["label"], 1),
    "slider": (["label", "from", "to"], 3),
    "wide_cell": (["text", "across", "down"], 1),
    "italic_text": (["text"], 1), "highlighted_text": (["text"], 1), "line_break": ([], 0),
    "definition_list": (["items"], 1), "meter": (["value", "out_of"], 2), "download_link": (["text", "file"], 2),
    "check_list": (["label", "from"], 2), "web_address_box": (["label", "optional"], 1),
    "phone_box": (["label", "optional"], 1), "search_box": (["label", "optional"], 1),
    "month_box": (["label", "optional"], 1), "week_box": (["label", "optional"], 1), "page_picture": (["file", "website"], 2),
    "file_box": (["label", "optional"], 1), "files_box": (["label", "optional"], 1),
    "hidden_box": (["value"], 1), "reset_button": (["label"], 1), "off_button": (["label"], 1),
    "superscript_text": (["text"], 1), "subscript_text": (["text"], 1), "deleted_text": (["text"], 1),
    "inserted_text": (["text"], 1), "underlined_text": (["text"], 1), "keyboard_text": (["text"], 1),
    "abbreviation": (["short", "meaning"], 2), "time_text": (["value"], 1),
    "page_direction": (["direction"], 1), "hide_from_search": ([], 0),
    "draw_circle": (["x", "y", "radius", "colour"], 3),
    "draw_rectangle": (["x", "y", "width", "height", "colour"], 4),
    "draw_line": (["x", "y", "to_x", "to_y", "colour"], 4),
    "draw_text": (["text", "x", "y", "colour"], 3),
}
BUILT_INS.update(LIBRARY)
BUILT_INS.update(PAGE_PARTS)
BUILT_INS["text_box"] = (["label", "optional", "suggestions"], 1)
BUILT_INS["number_box"] = (["label", "at_least", "at_most", "optional", "start", "off", "locked"], 1)
BUILT_INS["text_box"] = (["label", "optional", "suggestions", "start", "off", "locked", "at_most"], 1)
BUILT_INS["long_text_box"] = (["label", "optional", "start", "off", "locked", "at_most"], 1)
for _box in ("email_box", "date_box", "time_box", "web_address_box", "phone_box", "search_box", "month_box", "week_box"):
    BUILT_INS[_box] = (["label", "optional", "start", "off", "locked"], 1)
BUILT_INS["checkbox"] = (["label", "start", "off"], 1)
BUILT_INS["drop_down"] = BUILT_INS["radio_buttons"] = (["label", "from", "start", "off"], 2)
BUILT_INS["link"] = (["text", "to", "new_tab", "icon", "as_button"], 2)
BUILT_INS["picture"] = (["file", "description", "to", "caption", "small"], 2)
BUILT_INS["table"] = (["rows", "headings", "caption", "totals", "row_headings"], 1)
BUILT_INS["video"] = (["file", "description", "loop", "autoplay", "muted", "subtitles", "cover"], 2)
BUILT_INS["audio"] = (["file", "description", "loop", "autoplay"], 2)
GIVES_ANSWER = {"long_text_box", "email_box", "password_box", "date_box", "time_box", "colour_box", "slider", "wide_cell", "file_box",
                "check_list", "web_address_box", "phone_box", "search_box", "month_box", "week_box", "files_box", "hidden_box"}
WEB = {"heading", "picture", "link", "text_box", "go_to", "drop_down", "radio_buttons", "checkbox", "number_box", "theme", "bullet_list", "table"} | set(PAGE_PARTS)
NO_ANSWER = {"show", "make_currency", "add", "remove", "end_program",
             "sort_a_to_z", "sort_z_to_a", "sort_low_to_high", "sort_high_to_low",
             "heading", "picture", "link", "go_to", "theme", "bullet_list", "table", "use_file"}
NO_ANSWER |= set(PAGE_PARTS) - GIVES_ANSWER
NO_ANSWER |= {"window_open", "window_set", "window_circle", "window_rectangle", "window_line", "window_text",
              "window_clear", "window_on_key", "window_on_click", "window_every", "window_show", "window_close"}
NO_ANSWER |= {"sign_out", "send_email", "send_reset_code", "go_to_website", "start_payment", "show_3d"}
NO_ANSWER |= {"insert_item", "delete_file", "write_csv", "write_file", "add_to_file", "reverse", "wait", "fail", "check_that", "make_folder"}
MATHS = {"+": "plus", "-": "minus", "*": "times", "/": "divide"}


def _gives(tree):
    """Whether these lines use "give:" themselves, not counting actions defined inside them."""
    return tree.data == "give_line" or any(isinstance(c, Tree) and c.data != "define" and _gives(c)
                                           for c in tree.children)


class Action:
    def __init__(self, name, inputs, body, path, node, from_elsewhere, defaults=None, thing=None):
        self.name, self.inputs, self.body = name, inputs, body
        self.defaults, self.thing = defaults or {}, thing
        self.methods = []
        self.parent = None
        self.path, self.node, self.from_elsewhere = path, node, from_elsewhere


class Scope:
    def __init__(self, action=None, names=()):
        self.action = action
        self.names = {name: f"v_{name}" for name in names}  # names usable here
        self.loop_names = {}      # for_each items, which exist only inside the loop
        self.position = None
        self.page = False
        self.in_button = False
        self.in_repeat = False
        self.outside = set()

    def inner(self):
        copy = Scope(self.action)
        copy.__dict__.update(self.__dict__)
        copy.loop_names = dict(self.loop_names)
        return copy

    def known(self, name):
        return self.loop_names.get(name) or self.names.get(name)


class Compiler:
    def __init__(self, path):
        self.path = Path(path)
        self.sources = {}
        self.actions = {}
        self.pages = {}
        self.sections = {}    # section name -> page it is on, when known
        self.for_visitor = []
        self.python = {}      # action name -> (file, inputs, how many must be given)
        self.top = []
        self.styles = []
        self.movements = []
        self.style_names = {}    # style_name -> the parts that carry it
        self.css = ""
        self.style_files = {}      # address -> a picture or font of yours that a style names
        self.problems = []
        self.warnings = []
        self.currencies = set()
        self.lines = []       # generated Python
        self.where = {}       # generated line number -> (file, source line)
        self.counter = 0
        self.file = self.path

    # ---- loading -----------------------------------------------------------

    def load(self, path, wanted=None, asked_by=None, seen=None):
        seen = set() if seen is None else seen
        if (path, wanted) in seen:
            return
        seen.add((path, wanted))
        if path not in self.sources:
            try:
                self.sources[path] = path.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeDecodeError):
                file, node = asked_by or (None, None)
                self.file = file
                raise self.problem(node, f"I couldn't open the file {path.name}.")
        tree = parse(self.sources[path], path)
        main = asked_by is None
        found = False
        for node in tree.children:
            if node.data in ("define", "thing_def"):
                name = str(node.children[0])
                if wanted not in (None, name):
                    continue
                found = True
                self.file = path
                inputs, defaults = self.parameters(node)
                if name in BUILT_INS:
                    self.problems.append(self.problem(node, f'"{name}" is already built in. Choose another name.'))
                elif name in self.actions and self.actions[name].path != path:
                    self.problems.append(self.problem(node, f'There are two actions called "{name}".'))
                elif name in self.actions and self.actions[name].node.meta.line != node.meta.line:
                    self.problems.append(self.problem(node, f'"{name}" is defined twice.'))
                elif len(set(inputs)) != len(inputs):
                    self.problems.append(self.problem(node, f'"{name}" lists the same input twice.'))
                elif node.data == "define":
                    self.actions[name] = Action(name, inputs, node.children[-1], path, node, not main, defaults)
                else:
                    thing = Action(name, inputs, None, path, node, not main, defaults, thing=name)
                    for part in node.children[1:]:
                        if isinstance(part, Tree) and part.data == "define":
                            method = str(part.children[0])
                            if method in inputs or method in [m.name for m in thing.methods]:
                                self.problems.append(self.problem(part, f'"{name}" already has "{method}".'))
                            given, optional = self.parameters(part)
                            thing.methods.append(Action(method, given, part.children[-1], path, part, not main, optional, thing=name))
                    self.actions[name] = thing
                    if node.children[1] is not None:
                        thing.parent = str(node.children[1])
                        if any(o.data == "thing_def" and str(o.children[0]) == thing.parent for o in tree.children):
                            self.load(path, thing.parent, (path, node), seen)
            elif node.data == "get_line":
                one, source = node.children
                other = path.parent / f"{source}.hn"
                installed = self.path.parent / "hn_libraries" / str(source) / f"{source}.hn"
                if not other.is_file() and installed.is_file():
                    other = installed
                self.load(other, None if one is None else str(one), (path, node), seen)
            elif node.data == "page_block":
                self.file = path
                name = str(node.children[0])
                if not main:
                    if wanted is None:
                        self.problems.append(self.problem(node, "Pages go in the program you run, not in a file you get."))
                elif name in self.pages:
                    self.problems.append(self.problem(node, f'There are two pages called "{name}".'))
                else:
                    takes = [] if node.children[1] is None else [str(node.children[1])]
                    if takes and name == "home":
                        self.problems.append(self.problem(node, 'The "home" page can\'t need an input.'))
                    self.pages[name] = Action(name, takes, node.children[-1], path, node, False)
            elif node.data == "style_block":
                if main:
                    self.styles.append(node)
                else:
                    self.file = path
                    self.problems.append(self.problem(node, "Styles go in the program you run, not in a file you get."))
            elif node.data == "movement_block":
                if main:
                    self.movements.append(node)
                else:
                    self.file = path
                    self.problems.append(self.problem(node, "Movements go in the program you run, not in a file you get."))
            elif main:
                self.top.append(node)
        if wanted and not found:
            self.file = asked_by[0]
            raise self.problem(asked_by[1], f'There is no action called "{wanted}" in {path.name}.')

    def parameters(self, node):
        """The input names of an action or thing, and the starting values of the optional ones."""
        inputs, defaults = [], {}
        for part in node.children[1:]:
            if not isinstance(part, Tree) or part.data != "parameter":
                continue
            token, value = part.children
            inputs.append(str(token))
            if value is not None:
                defaults[str(token)] = value
            elif defaults:
                self.problems.append(self.problem(token, "Inputs with a starting value go after the others."))
        return inputs, defaults

    def inherit(self, thing, done, chain):
        """Gives a thing the inputs and actions of the thing it is built on."""
        if thing.name in done or thing.parent is None:
            return
        self.file = thing.path
        parent = self.actions.get(thing.parent)
        if parent is None or not parent.thing or thing.name in chain:
            self.problems.append(self.problem(thing.node, f'"{thing.name}" can\'t be built on "{thing.parent}".'))
            done.add(thing.name)
            return
        self.inherit(parent, done, chain + [thing.name])
        own = [m.name for m in thing.methods]
        inputs = list(dict.fromkeys(parent.inputs + thing.inputs))
        thing.defaults = {**parent.defaults, **thing.defaults}
        thing.inputs = sorted(inputs, key=lambda n: n in thing.defaults)
        thing.methods += [Action(m.name, m.inputs, m.body, m.path, m.node, m.from_elsewhere, m.defaults, thing=thing.name)
                          for m in parent.methods if m.name not in own]
        done.add(thing.name)

    def units(self):
        """Every action and method that has a body."""
        for action in self.actions.values():
            yield from (action.methods if action.thing else [action])

    # ---- helpers -----------------------------------------------------------

    def problem(self, node, message, hint=None, word=None):
        line = column = None
        length = 1
        if isinstance(node, Token):
            line, column, length = node.line, node.column, len(node)
        elif node is not None:
            line, column = node.meta.line, node.meta.column
            if word:
                text = self.sources[self.file].split("\n")[line - 1]
                found = re.search(rf"\b{re.escape(word)}\b", text[column - 1:])
                if found:
                    column, length = column + found.start(), len(word)
        return Problem(message, self.file, line, column, length, hint)

    def complain(self, node, message, hint=None, word=None):
        self.problems.append(self.problem(node, message, hint, word))

    def emit(self, depth, text, node=None):
        self.lines.append("    " * depth + text)
        if node is not None:
            self.where[len(self.lines)] = (self.file, node.meta.line)

    def unique(self):
        self.counter += 1
        return self.counter

    def find_currencies(self):
        for source in self.sources.values():
            code = re.sub(r"//[^\n]*", "", source)
            self.currencies.update(re.findall(r'\bmake_currency\s*\(\s*(?:letters\s*:\s*)?"([^\W\d_]+)"', code))

    def letter_money(self, text):
        match = re.fullmatch(r"([^\W\d_]+)(\d+(\.\d+)?)", text)
        if match and match.group(1) in self.currencies:
            return f"rt.money({match.group(1)!r}, {match.group(2)!r})"
        return None

    # ---- compiling ---------------------------------------------------------

    def compile(self):
        self.load(self.path)
        self.find_currencies()
        done = set()
        for thing in [a for a in self.actions.values() if a.thing]:
            self.inherit(thing, done, [])

        kept = []
        global_names = []

        def collect(node):
            if not isinstance(node, Tree):
                return
            if node.data == "set_line" and node.children[2] is None:
                global_names.append(str(node.children[1]))
            elif node.data == "set_many":
                global_names.extend(str(c) for c in node.children[:-1])
            elif node.data == "together_block":
                pass
            elif node.data == "visitor_line":
                global_names.append(str(node.children[0]))
            elif node.data == "keep_line":
                global_names.append(str(node.children[0]))
                kept.append(str(node.children[0]))
            for child in node.children:
                collect(child)

        self.file = self.path
        for node in self.top:
            collect(node)
        self.global_names = set(global_names)

        self.load_python()
        for name, (path, _, _) in self.python.items():
            self.emit(0, f"a_{name} = rt.from_python({str(path)!r}, {name!r})")
        self.find_sections()
        for action in self.actions.values():
            self.file = action.path
            if action.thing:
                self.compile_thing(action)
            else:
                self.compile_action(action)
        for page in self.pages.values():
            self.file = page.path
            self.compile_action(page, page=True)
        self.compile_styles()     # after the pages, which say what each style_name is on
        if self.pages and "home" not in self.pages:
            first = next(iter(self.pages.values()))
            self.file = first.path
            self.complain(first.node, 'A website needs a page called "home".')

        self.file = self.path
        scope = Scope()
        for node in self.top:
            self.statement(node, scope, 0)

        if not self.problems:
            Checker(self).run()
        if self.problems:
            raise Problems(self.problems)
        return "\n".join(self.lines) + "\n"

    def load_python(self):
        """Makes the functions in each use_file("x.py") usable as actions."""
        for node in self.top:
            if node.data != "call_line" or str(node.children[0].children[0]) != "use_file":
                continue
            name = self.file_name(node.children[0])
            if not name or not name.endswith(".py"):
                continue
            path = self.path.parent / name
            try:
                tree = ast.parse(path.read_text(encoding="utf-8-sig"))
            except (OSError, UnicodeDecodeError):
                continue      # reported where use_file is compiled
            except SyntaxError as error:
                self.complain(node, f"{name} has a Python mistake on line {error.lineno}: {error.msg}.")
                continue
            for part in tree.body:
                if not isinstance(part, ast.FunctionDef) or part.name.startswith("_"):
                    continue
                if part.name in BUILT_INS or part.name in self.actions or part.name in self.python:
                    self.complain(node, f'"{part.name}" in {name} is already the name of an action.')
                    continue
                inputs = [a.arg for a in part.args.posonlyargs + part.args.args]
                self.python[part.name] = (path, inputs, len(inputs) - len(part.args.defaults))

    def file_name(self, call):
        """The quoted file name given to use_file, or None."""
        arguments = call.children[1]
        if arguments is None or len(arguments.children) != 1:
            return None
        value = arguments.children[0]
        if value.data == "labelled":
            value = value.children[1]
        if value.data != "text":
            return None
        return str(value.children[0])[1:-1]

    def use_file(self, node, scope, depth):
        call = node.children[0]
        name = self.file_name(call)
        kind = Path(name).suffix.lower() if name else ""
        if kind not in (".css", ".js", ".html", ".py"):
            self.complain(node, 'use_file needs the name of a .css, .js, .html or .py file in quotes.')
        elif not (self.path.parent / name).is_file():
            self.complain(node, f'I can\'t find "{name}" next to your program.')
        elif kind == ".py":
            if scope.action is not None or depth or self.file != self.path:
                self.complain(node, "A Python file is used at the top of the program, outside any { }.")
        elif kind == ".html" and scope.action is None:
            self.complain(node, "A piece of HTML goes on a page.")
        else:
            self.emit(depth, f"web.use_file({name!r})", node)

    def find_sections(self):
        owners = [(name, page, name) for name, page in self.pages.items()]
        owners += [(None, action, None) for action in self.units()]
        for _, owner, page in owners:
            self.file = owner.path
            for node in owner.body.iter_subtrees_topdown():
                if node.data != "section_block":
                    continue
                name = str(node.children[0])
                if name in self.pages:
                    self.complain(node, f'"{name}" is already a page. Give the section another name.')
                elif name in self.sections:
                    self.complain(node, f'There are two sections called "{name}".')
                self.sections[name] = page
        self.file = self.path
        for node in self.top:
            for part in node.iter_subtrees():
                if part.data in ("section_block", "button_block", "box_block", "fold_block", "popup_block", "tab_block", "drawing_block"):
                    self.complain(part, "Sections, buttons, cards, columns and menus only work on a page.")

    def compile_styles(self):
        self.file = self.path
        if self.styles and not self.pages:
            self.complain(self.styles[0], '"style" only works in a website.')
        if self.movements and not self.pages:
            self.complain(self.movements[0], '"movement" only works in a website.')
        warn = lambda token, message, hint: self.warnings.append(self.problem(token, message, hint))
        def read(lines):
            found = []
            for line in lines:
                name, value = line.children
                value = str(value)
                found.append((name, str(name), value[1:-1] if value.startswith('"') else value))
            return found

        css, movements = [], []
        def file_address(token, name):
            """Where the browser will find a file of yours that a style names."""
            folder = self.path.parent.resolve()
            path = (folder / name).resolve()
            kind = path.suffix.lower()
            if kind not in web.PICTURE_TYPES and kind not in web.FONT_TYPES:
                self.complain(token, f'A style can use pictures and fonts, not "{name}".')
            elif folder not in path.parents or not path.is_file():
                self.complain(token, f'I can\'t find "{name}" next to your program.')
            place = "/pictures/" if kind in web.PICTURE_TYPES else "/files/"
            address = place + quote(path.relative_to(folder).as_posix()) if folder in path.parents else ""
            self.style_files[address] = path
            return address

        for node in self.movements:
            name, *steps = node.children
            if str(name) in movements:
                self.complain(name, f'There are two movements called "{name}".')
            movements.append(str(name))
            css.append(style.movement(str(name), [(s.children[0], read(s.children[1:])) for s in steps], self.complain, warn))
        for node in self.styles:
            target, inside, when, *lines = node.children
            outer = None if inside is None else inside.children[0]
            css.append(style.rules(target, when, read(lines), self.sections, self.complain, warn,
                                   outer, self.style_names, movements, file_address))
        narrow = [node.children[0] for node in self.styles if str(node.children[2]) == "in_narrow_space"]
        if narrow and not any("container-type" in part for part in css):
            self.complain(narrow[0], '"in_narrow_space" needs to know which box to measure. '
                          'Give the box around it: container_type: "inline-size";')
        if movements:     # some people ask their device for less movement
            css.append("@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }")
        self.css = "\n".join(part for part in css if part)

    def compile_thing(self, thing):
        for method in thing.methods:
            self.file = method.path
            self.compile_action(method)
        self.file = thing.path
        scope = Scope(thing)
        self.emit(0, f"def a_{thing.name}({self.signature(thing)}):", thing.node)
        self.fill_defaults(thing, scope)
        fields = ", ".join(f"{name!r}: v_{name}" for name in thing.inputs)
        methods = ", ".join(f"{m.name!r}: m_{thing.name}_{m.name}" for m in thing.methods)
        self.emit(1, f"return rt.Thing({thing.name!r}, {{{fields}}}, {{{methods}}})", thing.node)

    def signature(self, action):
        return ", ".join(f"v_{n}=rt.MISSING" if n in action.defaults else f"v_{n}" for n in action.inputs)

    def fill_defaults(self, action, scope, depth=1):
        for name in action.inputs:
            if name in action.defaults:
                self.emit(depth, f"if v_{name} is rt.MISSING:", action.node)
                self.emit(depth + 1, f"v_{name} = {self.value(action.defaults[name], scope)}", action.node)
            scope.names[name] = f"v_{name}"

    def compile_action(self, action, page=False):
        outer = () if action.from_elsewhere else self.global_names
        scope = Scope(action, outer)
        scope.page = page
        method = action.thing is not None
        if method:
            scope.names["this"] = "v_this"
        scope.outer = set(outer) - set(action.inputs)
        scope.locals = set(action.inputs)
        inputs = self.signature(action)
        if method:
            inputs = "v_this" + (", " + inputs if inputs else "")
        prefix = f"m_{action.thing}" if method else "p" if page else "a"
        self.emit(0, f"def {prefix}_{action.name}({inputs}):", action.node)
        start = len(self.lines)
        self.emit(1, "kinds = {}")
        self.fill_defaults(action, scope)
        if not action.body.children and not page:
            self.warnings.append(self.problem(action.node, f'"{action.name}" has nothing in it yet.'))
            self.emit(1, f"raise rt.Failure('\"{action.name}\" is not written yet.')", action.node)
        for node in action.body.children:
            self.statement(node, scope, 1)
        self.declare_outside(scope, start, 1)

    def do_define(self, node, scope, depth):
        """An action inside an action or page. It reads the names around it and is held like any value."""
        name = str(node.children[0])
        if scope.action is None:
            self.complain(node, f'Put "{name}" outside these braces, or inside an action or a page.')
            return
        if name in BUILT_INS or name in self.actions or scope.known(name):
            self.complain(node.children[0], f'"{name}" is already used here. Choose another name.')
        inputs, defaults = self.parameters(node)
        code = scope.names[name] = f"v_{name}"
        scope.locals.add(name)
        action = Action(name, inputs, node.children[-1], self.file, node, False, defaults)
        inner = Scope(action)
        inner.names = {**scope.names, **scope.loop_names}
        inner.page = False
        inner.outer = set(inner.names) - set(inputs)
        inner.locals = set(inputs)
        self.emit(depth, f"def {code}({self.signature(action)}):", node)
        start = len(self.lines)
        self.emit(depth + 1, "kinds = {}", node)
        self.fill_defaults(action, inner, depth + 1)
        self.block(action.body, inner, depth + 1)
        self.declare_outside(inner, start, depth + 1)

    def declare_outside(self, scope, start, depth):
        if scope.outside:
            names = ", ".join(sorted(f"v_{n}" for n in scope.outside))
            self.lines.insert(start, "    " * depth + "global " + names)
            self.where = {(n + 1 if n > start else n): v for n, v in self.where.items()}

    def block(self, node, scope, depth):
        if not node.children:
            self.emit(depth, "pass")
        for child in node.children:
            self.statement(child, scope, depth)

    def statement(self, node, scope, depth):
        getattr(self, "do_" + node.data)(node, scope, depth)

    def do_set_line(self, node, scope, depth):
        outside, token, path, value = node.children
        self.assign(node, scope, depth, outside, token, path, self.value(value, scope))

    def assign(self, node, scope, depth, outside, token, path, value_code):
        name = str(token)
        if path is not None:
            steps = path.children
            if name in scope.loop_names or scope.known(name):
                target = scope.known(name)
            else:
                target = self.name_code(token, scope)
            for step in steps[:-1]:
                if step.data == "index":
                    target = f"rt.lookup({target}, {self.value(step.children[0], scope)})"
                else:
                    target = f"rt.field({target}, {str(step.children[0])!r})"
            last = steps[-1]
            if last.data == "index":
                self.emit(depth, f"rt.put({target}, {self.value(last.children[0], scope)}, {value_code})", node)
            else:
                self.emit(depth, f"rt.set_field({target}, {str(last.children[0])!r}, {value_code})", node)
        elif name == "this":
            self.complain(token, '"this" is the thing itself. Change one of its values, such as this.name.')
        elif name in scope.loop_names:
            self.complain(token, f'"{name}" is the for_each item, so it can\'t be replaced.')
        elif scope.action is None:
            if outside:
                self.complain(node, '"outside" is only needed inside an action.', word="outside")
            scope.names[name] = f"v_{name}"
            self.emit(depth, f"v_{name} = rt.same(_kinds, {name!r}, {value_code})", node)
        elif outside:
            if name not in scope.outer or name not in self.global_names:
                self.complain(token, f'There is no "{name}" at the top of the program to replace.')
            scope.outside.add(name)
            self.emit(depth, f"v_{name} = rt.same(_kinds, {name!r}, {value_code})", node)
        else:
            if name in scope.outer:
                self.complain(token, f'"{name}" already exists outside this action.',
                              f"To replace it, write: set outside {name} = ...;")
            scope.locals.add(name)
            scope.names[name] = f"v_{name}"
            self.emit(depth, f"v_{name} = rt.same(kinds, {name!r}, {value_code})", node)
        self.emit(depth, "_store.save()", node)

    def do_set_many(self, node, scope, depth):
        *tokens, value = node.children
        number = self.unique()
        self.emit(depth, f"many{number} = rt.several({self.value(value, scope)}, {len(tokens)})", node)
        for index, token in enumerate(tokens):
            self.assign(node, scope, depth, None, token, None, f"many{number}[{index}]")

    def do_method_line(self, node, scope, depth):
        token, field, arguments = node.children
        self.emit(depth, self.method(self.name_code(token, scope), field, arguments, scope), node)
        self.emit(depth, "_store.save()", node)

    def method(self, target, name, arguments, scope):
        codes = []
        for argument in [] if arguments is None else arguments.children:
            if argument.data == "labelled":
                codes.append(f"v_{argument.children[0].children[0]}={self.value(argument.children[1], scope)}")
            else:
                codes.append(self.value(argument, scope))
        return f"rt.method({', '.join([target, repr(str(name)), *codes])})"

    def do_together_block(self, node, scope, depth):
        lines = node.children[0].children
        if not all(l.data == "set_line" and l.children[0] is None and l.children[2] is None for l in lines):
            self.complain(node, 'Inside "together", write only lines such as: set name = ...;')
            return
        if not lines:
            return
        codes = [f"lambda: {self.value(l.children[3], scope)}" for l in lines]
        number = self.unique()
        self.emit(depth, f"done{number} = rt.together([{', '.join(codes)}])", node)
        for index, line in enumerate(lines):
            self.assign(line, scope, depth, None, line.children[1], None, f"done{number}[{index}]")

    def do_keep_line(self, node, scope, depth):
        token, value, was = node.children
        name = str(token)
        if scope.action is not None or depth:
            self.complain(node, '"keep" goes at the top of the program, outside any { }.', word="keep")
        start = self.value(value, scope)
        old = None if was is None else str(was)
        scope.names[name] = f"v_{name}"
        self.emit(depth, f"v_{name} = rt.same(_kinds, {name!r}, _store.keep({name!r}, {old!r}, lambda: {start}))", node)
        self.emit(depth, f"_store.watch({name!r}, lambda: v_{name})", node)
        self.emit(depth, "_store.save()", node)

    def do_visitor_line(self, node, scope, depth):
        token, value = node.children
        name = str(token)
        if scope.action is not None or depth:
            self.complain(node, '"keep_for_visitor" goes at the top of the program, outside any { }.')
        elif not self.pages:
            self.complain(node, '"keep_for_visitor" only works in a website. Use "keep" here.')
        elif name in scope.names:
            self.complain(token, f'"{name}" already exists.')
        start = self.value(value, scope)
        scope.names[name] = f"v_{name}"
        self.for_visitor.append(name)
        self.emit(depth, f"_visitor[{name!r}] = lambda: {start}", node)
        self.emit(depth, f"v_{name} = rt.same(_kinds, {name!r}, _visitor[{name!r}]())", node)

    def do_call_line(self, node, scope, depth):
        call = node.children[0]
        name = str(call.children[0])
        if name == "add":
            return self.do_add(call, scope, depth)
        if name == "use_file":
            return self.use_file(node, scope, depth)
        code = self.call(call, scope, needs_answer=False)
        if name == "make_currency":
            code = "pass"
        self.emit(depth, code, node)
        if name in ("remove", "reverse", "insert_item", "remove_at") or name.startswith("sort_"):
            self.emit(depth, "_store.save()", node)

    def do_add(self, call, scope, depth):
        given = self.inputs(call, scope)
        if given is None:
            return
        value = self.value(given["value"], scope)
        target = given["to"]
        if target.data == "name":
            token = target.children[0]
            name = str(token)
            code = self.name_code(token, scope)
            if name in scope.loop_names or (scope.action and name in scope.outer and name not in scope.outside):
                self.emit(depth, f"rt.add_to_outside({code}, {value}, {name!r})", call)
            else:
                self.emit(depth, f"{code} = rt.add({code}, {value})", call)
        elif target.data == "lookup":
            box, key = self.value(target.children[0], scope), self.value(target.children[1], scope)
            number = self.unique()
            self.emit(depth, f"box{number}, key{number} = {box}, {key}", call)
            self.emit(depth, f"rt.put(box{number}, key{number}, rt.add(rt.lookup(box{number}, key{number}), {value}))", call)
        elif target.data == "field":
            box, field = self.value(target.children[0], scope), str(target.children[1])
            number = self.unique()
            self.emit(depth, f"box{number} = {box}", call)
            self.emit(depth, f"rt.set_field(box{number}, {field!r}, rt.add(rt.field(box{number}, {field!r}), {value}))", call)
        else:
            self.complain(call, '"add" needs a name to add to, such as add(task, to: tasks);', word="add")
        self.emit(depth, "_store.save()", call)

    def do_if_block(self, node, scope, depth):
        condition, block, *rest = node.children
        self.emit(depth, f"if rt.truth({self.value(condition, scope)}):", node)
        self.block(block, scope, depth + 1)
        for part in rest:
            if part is None:
                continue
            if part.data == "or_if":
                self.emit(depth, f"elif rt.truth({self.value(part.children[0], scope)}):", part)
            else:
                self.emit(depth, "else:", part)
            self.block(part.children[-1], scope, depth + 1)

    def do_repeat_block(self, node, scope, depth):
        count, block = node.children
        inner = scope.inner()
        inner.in_repeat = True
        self.emit(depth, "try:", node)
        if count is None:
            self.emit(depth + 1, "while True:", node)
        else:
            self.emit(depth + 1, f"for _ in rt.repeat_count({self.value(count, scope)}):", node)
        self.loop_body(block, inner, depth + 2)
        self.emit(depth, "except rt.Stop:", node)
        self.emit(depth + 1, "pass")

    def do_for_each_block(self, node, scope, depth):
        token, values, block = node.children
        number = self.unique()
        source = self.value(values, scope)
        inner = scope.inner()
        inner.loop_names[str(token)] = f"item{number}"
        inner.position = f"position{number}"
        inner.in_repeat = True
        self.emit(depth, "try:", node)
        self.emit(depth + 1, f"for position{number}, item{number} in enumerate(rt.items({source}), 1):", node)
        self.loop_body(block, inner, depth + 2)
        self.emit(depth, "except rt.Stop:", node)
        self.emit(depth + 1, "pass")

    def loop_body(self, block, scope, depth):
        if not any(True for _ in block.find_data("skip_line")):
            return self.block(block, scope, depth)
        self.emit(depth, "try:", block)
        self.block(block, scope, depth + 1)
        self.emit(depth, "except rt.Skip:", block)
        self.emit(depth + 1, "pass")

    def do_while_block(self, node, scope, depth):
        condition, block = node.children
        inner = scope.inner()
        inner.in_repeat = True
        self.emit(depth, "try:", node)
        self.emit(depth + 1, f"while rt.truth({self.value(condition, scope)}):", node)
        self.loop_body(block, inner, depth + 2)
        self.emit(depth, "except rt.Stop:", node)
        self.emit(depth + 1, "pass")

    def do_skip_line(self, node, scope, depth):
        if not scope.in_repeat:
            self.complain(node, '"skip" only works inside a loop.', word="skip")
        self.emit(depth, "raise rt.Skip()", node)

    def do_fold_block(self, node, scope, depth):
        label, block = node.children
        self.emit(depth, f"with web.fold_out({self.value(label, scope)}):", node)
        self.block(block, scope, depth + 1)

    def do_popup_block(self, node, scope, depth):
        self.wrap(node, scope, depth, "popup")

    def do_tab_block(self, node, scope, depth):
        self.wrap(node, scope, depth, "tab")

    def do_drawing_block(self, node, scope, depth):
        width, label, height, block = node.children
        if str(label.children[0]) != "height":
            self.complain(node, "Write it as: drawing(300, height: 200) { }")
        self.emit(depth, f"with web.drawing({self.value(width, scope)}, {self.value(height, scope)}):", node)
        self.block(block, scope, depth + 1)

    def wrap(self, node, scope, depth, part):
        *inputs, block = node.children
        values = ", ".join(self.value(v, scope) for v in inputs)
        self.emit(depth, f"with web.{part}({values}):", node)
        self.block(block, scope, depth + 1)

    def do_try_block(self, node, scope, depth):
        attempt, *handlers, afterwards = node.children
        if not handlers and afterwards is None:
            self.complain(node, '"try" needs "if_it_fails" or "afterwards" after it.')
            return
        self.emit(depth, "try:", node)
        self.block(attempt, scope, depth + 1)
        if handlers:
            self.emit(depth, "except Exception as problem:", node)
            self.emit(depth + 1, "lib.remember(problem)", node)
            catch_all = False
            for index, handler in enumerate(handlers):
                which, block = handler.children
                if catch_all:
                    self.complain(handler, 'The "if_it_fails" without a kind goes last.')
                if which is None:
                    catch_all = True
                    test = "if True:" if index == 0 else "else:"
                else:
                    test = f"{'if' if index == 0 else 'elif'} rt.problem_is(problem, {self.value(which, scope)}):"
                self.emit(depth + 1, test, handler)
                self.block(block, scope, depth + 2)
            if not catch_all:
                self.emit(depth + 1, "else:", node)
                self.emit(depth + 2, "raise", node)
        if afterwards is not None:
            self.emit(depth, "finally:", afterwards)
            self.block(afterwards.children[0], scope, depth + 1)

    def do_give_line(self, node, scope, depth):
        value = self.value(node.children[0], scope)
        if scope.action is None or scope.page:
            self.complain(node, '"give:" only works inside an action.', word="give")
        else:
            self.emit(depth, f"yield {value}", node)

    def do_section_block(self, node, scope, depth):
        name, block = node.children
        self.emit(depth, f"with web.section({str(name)!r}):", node)
        self.block(block, scope, depth + 1)

    def do_box_block(self, node, scope, depth):
        kind, block = node.children
        self.emit(depth, f"with web.box({str(kind.children[0])!r}):", node)
        self.block(block, scope, depth + 1)

    def do_button_block(self, node, scope, depth):
        label, named, block = node.children
        if scope.in_button:
            self.complain(node, "A button can't be inside another button.")
        inner = scope.inner()
        inner.in_button = True
        press = f"web.button({self.value(label, scope)})"
        if named is not None:
            press = self.styled(named.children[0], "button", press, scope)
        self.emit(depth, f"if {press}:", node)
        self.block(block, inner, depth + 1)
        self.emit(depth + 1, "web.done()", node)

    def do_stop_line(self, node, scope, depth):
        if not scope.in_repeat:
            self.complain(node, '"stop" only works inside a loop.', "To end the program, write end_program();", "stop")
        self.emit(depth, "raise rt.Stop()", node)

    def do_answer_line(self, node, scope, depth):
        values = [self.value(child, scope) for child in node.children]
        value = values[0] if len(values) == 1 else f"[{', '.join(values)}]"
        if scope.action is not None and _gives(scope.action.body):
            self.complain(node, 'An action that uses "give:" can\'t also use "answer:".', word="answer")
        elif scope.action is None or scope.page:
            self.complain(node, '"answer:" only works inside an action.', word="answer")
        else:
            self.emit(depth, f"return {value}", node)

    # ---- values ------------------------------------------------------------

    def name_code(self, token, scope):
        name = str(token)
        code = scope.known(name)
        if code:
            return code
        known = list(scope.names) + list(scope.loop_names)
        self.complain(token, f'I don\'t know what "{name}" is.', did_you_mean(name, known))
        return "None"

    def value(self, node, scope):
        kind = node.data
        parts = node.children
        if kind == "number":
            text = str(parts[0])
            return repr(float(text) if "." in text else int(text))
        if kind == "money":
            text = str(parts[0])
            return f"rt.money({text[0]!r}, {text[1:]!r})"
        if kind == "letter_money":
            code = self.letter_money(str(parts[0]))
            if not code:
                self.complain(parts[0], f'I don\'t know the currency in "{parts[0]}".',
                              'Declare it first, such as make_currency("KSh");')
            return code or "None"
        if kind == "text":
            return self.text(parts[0], scope)
        if kind == "name":
            token = parts[0]
            if not scope.known(str(token)):
                money = self.letter_money(str(token))
                if money:
                    return money
            name = str(token)
            if not scope.known(name) and (name in self.actions or name in self.python):
                return f"a_{name}"
            return self.name_code(token, scope)
        if kind == "quick":
            inner = scope.inner()
            inner.names = dict(scope.names)
            inner.loop_names = dict(scope.loop_names)
            names = [str(p) for p in parts[:-1] if p is not None]
            for name in names:
                inner.loop_names.pop(name, None)
                inner.names[name] = f"v_{name}"
            body = self.value(parts[-1], inner)
            self.scope = scope
            return f"(lambda {', '.join(f'v_{n}' for n in names)}: {body})"
        if kind == "call":
            return self.call(node, scope, needs_answer=True)
        if kind == "list_value":
            return "[" + ", ".join(self.value(p, scope) for p in parts if p is not None) + "]"
        if kind == "map_value":
            pairs = [f"({self.value(p.children[0], scope)}, {self.value(p.children[1], scope)})"
                     for p in parts if p is not None]
            return f"rt.make_map([{', '.join(pairs)}])"
        if kind == "lookup":
            return f"rt.lookup({self.value(parts[0], scope)}, {self.value(parts[1], scope)})"
        if kind == "method":
            return self.method(self.value(parts[0], scope), parts[1], parts[2], scope)
        if kind == "field":
            return f"rt.field({self.value(parts[0], scope)}, {str(parts[1])!r})"
        if kind == "length_of_time":
            return f"rt.duration({self.value(parts[0], scope)}, {str(parts[1])!r})"
        if kind == "negative":
            return f"rt.negative({self.value(parts[0], scope)})"
        if kind in ("add_or_take", "multiply_or_divide"):
            return f"rt.{MATHS[str(parts[1])]}({self.value(parts[0], scope)}, {self.value(parts[2], scope)})"
        if kind == "compare":
            word = str(parts[1])
            word = "is_" if word == "is" else word
            return f"rt.{word}({self.value(parts[0], scope)}, {self.value(parts[2], scope)})"
        if kind in ("all_of", "any_of"):
            joiner = " and " if kind == "all_of" else " or "
            return "(" + joiner.join(f"rt.truth({self.value(p, scope)})" for p in parts) + ")"
        if kind == "negation":
            return f"(not rt.truth({self.value(parts[0], scope)}))"
        if kind == "position":
            if not scope.position:
                self.complain(node, '"position" only exists inside for_each.', word="position")
            return scope.position or "None"
        simple = {"nothing": "None", "yes": "True", "no": "False", "today": "rt.today()",
                  "tomorrow": "rt.today(1)", "yesterday": "rt.today(-1)", "now": "rt.now()"}
        return simple[kind]

    def text(self, token, scope):
        raw = str(token)
        if raw.startswith('"""'):
            raw = raw[3:-3].removeprefix("\n").removesuffix("\n")
        else:
            raw = raw[1:-1]
        raw = re.sub(r'\\(["\\])', r"\1", raw)
        pieces = []
        literal = ""
        for match in re.finditer(r"\{\{|\}\}|\{([^{}]*)\}|[{}]|[^{}]+", raw):
            found = match.group(0)
            if found in ("{{", "}}"):
                literal += found[0]
            elif match.group(1) is not None:
                name = match.group(1)
                if name == "position" and scope.position:
                    code = scope.position
                elif scope.known(name):
                    code = scope.known(name)
                else:
                    self.complain(token, f'I don\'t know what "{name}" is.',
                                  did_you_mean(name, list(scope.names) + list(scope.loop_names)))
                    code = "None"
                if literal:
                    pieces.append(repr(literal))
                    literal = ""
                pieces.append(f"rt.words({code})")
            elif found in "{}":
                self.complain(token, "A brace in text has no partner.", "To show a brace itself, write it twice: {{")
            else:
                literal += found
        if literal or not pieces:
            pieces.append(repr(literal))
        return pieces[0] if len(pieces) == 1 else "(" + " + ".join(pieces) + ")"

    def inputs(self, call, scope):
        """Matches the inputs of a call to the names the action expects."""
        token, arguments = call.children
        name = str(token)
        if name in BUILT_INS:
            expected, needed = BUILT_INS[name]
        elif name in self.actions:
            expected = self.actions[name].inputs
            needed = len(expected) - len(self.actions[name].defaults)
        elif name in self.python:
            _, expected, needed = self.python[name]
        else:
            self.complain(token, f'I don\'t know an action called "{name}".',
                          did_you_mean(name, list(BUILT_INS) + list(self.actions) + list(self.python)))
            return None
        given = {}
        for index, argument in enumerate([] if arguments is None else arguments.children):
            if argument.data == "labelled":
                label = str(argument.children[0].children[0])
                value = argument.children[1]
            else:
                label = expected[0] if expected else None
                value = argument
            if label is None:
                self.complain(token, f'"{name}" takes nothing inside its parentheses.')
                return None
            if label not in expected:
                self.complain(token, f'"{name}" has no input called "{label}".', did_you_mean(label, expected))
                return None
            if label in given:
                self.complain(token, f'"{label}" is given twice.')
                return None
            given[label] = value
        missing = [label for label in expected[:needed] if label not in given]
        if missing:
            self.complain(token, f'"{name}" also needs: {", ".join(missing)}.')
            return None
        return given

    def target(self, call, name, node):
        """The page or section named by link or go_to."""
        known = list(self.pages) + ([] if name == "go_to" else list(self.sections))
        what = "page" if name == "go_to" else "page or section"
        if name != "go_to" and node.data == "text":
            address = str(node.children[0])[1:-1]
            if address.startswith(("http://", "https://", "mailto:", "tel:")):
                return repr(address)
        if node.data == "call":
            page, arguments = node.children
            page = str(page)
            given = [] if arguments is None else arguments.children
            if page in self.pages and self.pages[page].inputs and len(given) == 1 and given[0].data != "labelled":
                return f"web.page_address({page!r}, {self.value(given[0], self.scope)})"
        if node.data == "name" and str(node.children[0]) in self.pages and self.pages[str(node.children[0])].inputs:
            self.complain(node.children[0], f'The page "{node.children[0]}" needs a value, such as {node.children[0]}(name).')
        if node.data != "name":
            self.complain(call.children[0], f'After "to:", write the name of a {what}, without quotation marks.')
            return "None"
        token = node.children[0]
        if str(token) not in known:
            self.complain(token, f'There is no {what} called "{token}".', did_you_mean(str(token), known))
        return repr(str(token))

    def styled(self, value, part, code, scope):
        """A page part with style_name: gets a name that a style block can use."""
        written = self.value(value, scope)
        try:
            name = ast.literal_eval(written)
        except (ValueError, SyntaxError):
            name = None
        if not isinstance(name, str) or not re.fullmatch(r"[a-z_][a-z0-9_]*", name):
            self.complain(value, 'style_name is one word in quotation marks, in small letters, such as "buy".')
            return code
        if name in style.TARGETS or name in self.sections:
            self.complain(value, f'"{name}" already means something in a style. Choose another style_name.')
        self.style_names.setdefault(name, set()).add(part)
        return f"web.styled({name!r}, lambda: {code})"

    def call(self, node, scope, needs_answer):
        name = str(node.children[0])
        arguments = [] if node.children[1] is None else node.children[1].children
        named = [a for a in arguments if a.data == "labelled" and str(a.children[0].children[0]) == "style_name"]
        if not named or not (name in WEB or name == "show") or name in self.actions:
            return self.plain_call(node, scope, needs_answer)
        if scope.action is None:
            self.complain(node.children[0], '"style_name" only works on a page.')
        rest = [a for a in arguments if a is not named[0]]
        inner = Tree(node.children[1].data, rest, node.children[1].meta) if rest else None
        code = self.plain_call(Tree(node.data, [node.children[0], inner], node.meta), scope, needs_answer)
        return self.styled(named[0].children[1], name, code, scope)

    def plain_call(self, node, scope, needs_answer):
        self.scope = scope
        name = str(node.children[0])
        if name not in BUILT_INS and name not in self.actions and name not in self.python and scope.known(name):
            arguments = [] if node.children[1] is None else node.children[1].children
            if any(a.data == "labelled" for a in arguments):
                self.complain(node.children[0], f'"{name}" holds an action, so give its inputs without names, in order.')
                return "None"
            codes = [self.value(a, scope) for a in arguments]
            return f"rt.call({', '.join([scope.known(name), repr(name), *codes])})"
        given = self.inputs(node, scope)
        if given is None:
            return "None"
        if name in WEB:
            if scope.action is None and name != "theme":
                self.complain(node.children[0], f'"{name}" only works on a page.')
            if needs_answer and name in NO_ANSWER:
                self.complain(node.children[0], f'"{name}" does something but gives no answer.')
            order, needed = BUILT_INS[name]
            codes = [self.target(node, name, given[label]) if label == "to" and name in ("link", "picture", "go_to") else self.value(given[label], scope)
                     for label in order[:needed]]
            codes += [f"{label}={self.target(node, name, given[label]) if label == 'to' else self.value(given[label], scope)}"
                      for label in order[needed:] if label in given]
            return f"web.{'quote_text' if name == 'quote' else name}({', '.join(codes)})"
        codes = {label: self.value(value, scope) for label, value in given.items()}
        if name in LIBRARY:
            if needs_answer and name in NO_ANSWER:
                self.complain(node.children[0], f'"{name}" does something but gives no answer.')
            order, needed = LIBRARY[name]
            arguments = [codes[label] for label in order[:needed]]
            arguments += [f"{label}={codes[label]}" for label in order[needed:] if label in codes]
            return f"lib.{name}({', '.join(arguments)})"
        if name == "use_file":
            self.complain(node.children[0], '"use_file" does something but gives no answer.')
            return "None"
        if name in self.python:
            order = self.python[name][1]
            given_in_order = []
            for label in order:
                if label not in codes:
                    break
                given_in_order.append(codes[label])
            if len(given_in_order) != len(codes):
                self.complain(node.children[0], f'Give the inputs of "{name}" in order, without skipping any.')
            return f"a_{name}({', '.join(given_in_order)})"
        if needs_answer and name in NO_ANSWER:
            self.complain(node.children[0], f'"{name}" does something but gives no answer.')
        if name not in BUILT_INS:
            return f"a_{name}({', '.join(f'v_{i}={codes[i]}' for i in self.actions[name].inputs if i in codes)})"
        if name == "end_program":
            return "rt.end_program()"
        if name == "make_currency":
            value = given["letters"]
            if value.data != "text" or not re.fullmatch(r'"[^\W\d_]+"', str(value.children[0])):
                self.complain(node, 'make_currency needs letters in quotes, such as make_currency("KSh");')
            return "None"
        order = BUILT_INS[name][0]
        arguments = []
        skipped = False
        for label in order:
            if label not in codes:
                skipped = True
                continue
            python_name = {"at_least": "at_least", "at_most": "at_most"}.get(label)
            arguments.append(f"{python_name}={codes[label]}" if skipped and python_name else codes[label])
        return f"rt.{name}({', '.join(arguments)})"


class Problems(Exception):
    def __init__(self, problems):
        super().__init__("problems")
        self.problems = problems
