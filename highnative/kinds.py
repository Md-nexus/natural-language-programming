"""Finds mistakes about kinds of value before the program runs (rules 16 and 44).

It only speaks when it is certain. Anything it can't work out is left to the
checks made while the program runs.
"""

import datetime

from lark import Tree

from . import runtime as rt

SAMPLES = {
    "a number": 1, "text": "a", "yes or no": True, "a list": [], "a map": {},
    "a date": datetime.date(2000, 1, 1), "a length of time": rt.Duration(1, "day"),
}
RESULTS = {
    "ask": "text", "ask_secret": "text", "protect": "text", "lowercase": "text", "trim_spaces": "text",
    "ask_number": "a number", "ask_whole_number": "a number", "count": "a number",
    "count_characters": "a number", "random_number": "a number",
    "confirm": "yes or no", "matches": "yes or no", "date": "a date", "text_box": "text", "long_text_box": "text", "email_box": "text", "password_box": "text",
    "time_box": "text", "colour_box": "text", "slider": "a number", "file_box": "text", "files_box": "a list", "hidden_box": "text", "uppercase": "text",
    "capitalise": "text", "join_text": "text", "replace_text": "text", "to_text": "text",
    "read_file": "text", "to_json": "text", "get_web": "text", "send_web": "text", "problem_message": "text",
    "split_text": "a list", "find_pattern": "a list", "has_pattern": "yes or no", "replace_pattern": "text", "run_program": "text", "program_inputs": "a list", "run_sql": "a list", "format_number": "text", "pad_text": "text", "lines_of": "a list", "unique_items": "a list",
    "list_files": "a list", "read_csv": "a list", "environment_value": "text", "check_list": "a list",
    "web_address_box": "text", "phone_box": "text", "search_box": "text", "month_box": "text", "week_box": "text", "numbers": "a list", "keys_of": "a list", "values_of": "a list",
    "starts_with": "yes or no", "ends_with": "yes or no", "file_exists": "yes or no", "checkbox": "yes or no", "number_box": "a number",
}
MATHS = {"+": rt.plus, "-": rt.minus, "*": rt.times, "/": rt.divide}
ORDER = {"is_more_than", "is_less_than", "is_at_least", "is_at_most"}


def sample(kind):
    if kind.startswith("money in "):
        return rt.Money(kind[len("money in "):], 1)
    return SAMPLES[kind]


class Checker:
    def __init__(self, compiler):
        self.compiler = compiler
        self.kinds = {}     # (action, name) -> the one kind it holds
        self.maybe = set()  # names that might hold nothing
        self.locals = {}
        self.reporting = False
        self.changed = False

    def run(self):
        units = [(None, self.compiler.top, self.compiler.path)]
        pages = [(f"page {p.name}", p) for p in self.compiler.pages.values()]
        for label, action in [(f"{a.thing}.{a.name}" if a.thing else a.name, a) for a in self.compiler.units()] + pages:
            names = set(action.inputs)
            for node in action.body.iter_subtrees():
                if node.data == "set_line" and node.children[0] is None and node.children[2] is None:
                    names.add(str(node.children[1]))
                elif node.data == "set_many":
                    names.update(str(c) for c in node.children[:-1])
            if action.thing:
                names.add("this")
                self.maybe.add((label, "this"))
            self.locals[label] = names
            self.maybe.update((label, n) for n in action.inputs)
            units.append((label, action.body.children, action.path))
        # Learn what every name holds (repeating, as one can depend on another), then report.
        self.changed = True
        while self.changed:
            self.changed = False
            self.walk_all(units)
        self.reporting = True
        self.walk_all(units)

    def walk_all(self, units):
        for action, nodes, path in units:
            self.compiler.file = path
            for node in nodes:
                self.statement(node, action, frozenset(), False)

    def key(self, name, action):
        return (action if name in self.locals.get(action, ()) else None, name)

    def error(self, node, message, quiet):
        if self.reporting and not quiet:
            self.compiler.complain(node, message)

    def warn(self, node, message):
        if self.reporting:
            self.compiler.warnings.append(self.compiler.problem(node, message))

    def learn(self, node, key, kind, quiet):
        if kind in (None, "nothing"):
            if key not in self.maybe:
                self.maybe.add(key)
                self.changed = True
            return
        old = self.kinds.get(key)
        if old is None:
            self.kinds[key] = kind
            self.changed = True
        elif old != kind:
            self.error(node, f'"{key[1]}" holds {old}, so it can\'t be given {kind}.', quiet)

    # quiet: inside try, a failure is expected to be caught, so it isn't reported
    def statement(self, node, action, loops, quiet):
        parts = node.children
        if node.data == "define":
            return      # its names are its own, so they are checked while it runs
        if node.data == "set_line":
            _, token, path, value = parts
            kind = self.value(value, action, loops, quiet)
            if path is not None:
                for step in path.children:
                    if step.data == "index":
                        self.value(step.children[0], action, loops, quiet)
            elif str(token) not in loops:
                self.learn(node, self.key(str(token), action), kind, quiet)
        elif node.data == "set_many":
            self.value(parts[-1], action, loops, quiet)
            for token in parts[:-1]:
                self.learn(node, self.key(str(token), action), None, quiet)
        elif node.data == "visitor_line":
            self.learn(node, (None, str(parts[0])), self.value(parts[1], action, loops, quiet), quiet)
        elif node.data == "keep_line":
            self.learn(node, (None, str(parts[0])), self.value(parts[1], action, loops, quiet), quiet)
        elif node.data == "call_line" and str(parts[0].children[0]) == "add":
            self.add(parts[0], action, loops, quiet)
        elif node.data == "while_block":
            self.condition(parts[0], action, loops, quiet)
            self.statement(parts[1], action, loops, quiet)
        elif node.data in ("if_block", "or_if"):
            self.condition(parts[0], action, loops, quiet)
            for part in parts[1:]:
                if part is not None:
                    self.statement(part, action, loops, quiet)
        elif node.data == "for_each_block":
            token, values, block = parts
            self.value(values, action, loops, quiet)
            self.statement(block, action, loops | {str(token)}, quiet)
        elif node.data == "try_block":
            self.statement(parts[0], action, loops, True)
            for part in parts[1:]:
                if part is None:
                    continue
                if part.data == "handler" and part.children[0] is not None:
                    self.value(part.children[0], action, loops, quiet)
                self.statement(part.children[-1], action, loops, quiet)
        else:
            for child in parts:
                if isinstance(child, Tree):
                    if child.data in STATEMENTS:
                        self.statement(child, action, loops, quiet)
                    else:
                        self.value(child, action, loops, quiet)

    def condition(self, node, action, loops, quiet):
        kind = self.value(node, action, loops, quiet)
        if kind not in (None, "yes or no", "nothing"):
            self.error(node, f"I need yes or no here, but this is {kind}.", quiet)

    def add(self, call, action, loops, quiet):
        given = self.arguments(call, ["value", "to"])
        if "value" not in given or "to" not in given:
            return
        value = self.value(given["value"], action, loops, quiet)
        target = self.value(given["to"], action, loops, quiet)
        if target not in (None, "a list", "nothing"):
            self.maths(call, rt.plus, target, value, quiet)

    def arguments(self, call, names):
        arguments = call.children[1]
        given = {}
        for argument in [] if arguments is None else arguments.children:
            if argument.data == "labelled":
                given[str(argument.children[0].children[0])] = argument.children[1]
            elif names:
                given[names[0]] = argument
        return given

    def maths(self, node, work, left, right, quiet):
        if left in (None, "nothing") or right in (None, "nothing"):
            return None
        try:
            return rt.kind(work(sample(left), sample(right)))
        except rt.Failure as failure:
            self.error(node, str(failure), quiet)
            return None

    def value(self, node, action, loops, quiet):
        """The kind of a value, or None when it can't be known."""
        kind, parts = node.data, node.children
        simple = {"number": "a number", "text": "text", "list_value": "a list", "map_value": "a map",
                  "yes": "yes or no", "no": "yes or no", "nothing": "nothing", "today": "a date",
                  "tomorrow": "a date", "yesterday": "a date"}
        if kind == "money":
            return f"money in {str(parts[0])[0]}"
        if kind == "name":
            name = str(parts[0])
            if name in loops:
                return None
            found = self.kinds.get(self.key(name, action))
            if found is None and self.key(name, action) in self.maybe:
                return None
            return found

        if kind == "quick":
            return None
        inner = [self.value(c, action, loops, quiet) if isinstance(c, Tree) else None for c in parts]
        if kind in simple:
            return simple[kind]
        if kind == "call":
            arguments = parts[1]
            for argument in [] if arguments is None else arguments.children:
                value = argument.children[1] if argument.data == "labelled" else argument
                self.value(value, action, loops, quiet)
            return RESULTS.get(str(parts[0]))
        if kind == "length_of_time":
            return "a length of time"
        if kind in ("add_or_take", "multiply_or_divide"):
            return self.maths(node, MATHS[str(parts[1])], inner[0], inner[2], quiet)
        if kind == "negative":
            return inner[0] if inner[0] == "a number" or str(inner[0]).startswith("money") else None
        if kind == "compare":
            self.compare(node, str(parts[1]), action, loops, inner[0], inner[2], quiet)
            return "yes or no"
        if kind in ("all_of", "any_of", "negation"):
            return "yes or no"
        return None

    def compare(self, node, word, action, loops, left, right, quiet):
        if word in ORDER:
            if None not in (left, right) and "nothing" not in (left, right):
                try:
                    getattr(rt, word)(sample(left), sample(right))
                except rt.Failure as failure:
                    self.error(node, str(failure), quiet)
            return
        if word not in ("is", "is_not"):
            return
        first, second = node.children[0], node.children[2]
        if first.data == "nothing":
            first, second, left, right = second, first, right, left
        if left is None or right is None or left == "nothing":
            return
        always = "never" if word == "is" else "always"
        if right == "nothing":
            if first.data != "name":
                return
            name = str(first.children[0])
            if name not in loops and self.key(name, action) not in self.maybe:
                self.warn(node, f'"{name}" always holds {left}, so this is {always} true.'
                          + (' Empty text is "", which is not nothing.' if left == "text" else ""))
        elif left != right:
            self.warn(node, f"This compares {left} with {right}, so it is {always} true.")


STATEMENTS = {"set_line", "keep_line", "call_line", "if_block", "or_if", "otherwise", "repeat_block",
              "for_each_block", "try_block", "stop_line", "answer_line", "block", "section_block", "button_block", "box_block", "fold_block", "while_block", "skip_line", "together_block", "popup_block", "tab_block", "drawing_block", "give_line", "set_many", "method_line", "define"}
