"""Reads source text into a tree, using grammar.lark."""

import re
from pathlib import Path

from lark import Lark
from lark.exceptions import UnexpectedCharacters, UnexpectedEOF, UnexpectedInput, UnexpectedToken

from .errors import Problem, did_you_mean

GRAMMAR = Path(__file__).resolve().parent / "grammar.lark"

KEYWORDS = (
    "set keep keep_for_visitor if or_if otherwise repeat times stop try if_it_fails today tomorrow yesterday now "
    "nothing yes no page section button columns card top_menu header footer sidebar fold_out while skip sentence tabs tab form_area popup drawing style movement thing together give afterwards article_area main_area search_area address_area get from contains define using answer for_each in position outside was is is_not "
    "is_more_than is_less_than is_at_least is_at_most and or not"
).split()

_parser = Lark(GRAMMAR.read_text(encoding="utf-8"), parser="lalr", regex=True,
               propagate_positions=True, maybe_placeholders=True)


def parse(source, path):
    try:
        return _parser.parse(source)
    except UnexpectedInput as error:
        raise _explain(error, source, path) from None


def _code_before(source, position):
    """The text before a position, without comments or trailing space."""
    head = re.sub(r'("(?:\\.|[^"\\\n])*")|//[^\n]*', lambda m: m.group(1) or " " * len(m.group(0)), source[:position])
    return head.rstrip()


def _explain(error, source, path):
    lines = source.split("\n")
    token = getattr(error, "token", None)
    at_end = isinstance(error, UnexpectedEOF) or (token is not None and token.type == "$END")
    position = len(source) if at_end else (error.pos_in_stream or 0)
    line = len(lines) if at_end else error.line
    column = None if at_end else error.column
    text = "" if at_end else str(token if token is not None else source[position:position + 1])
    expected = set(getattr(error, "expected", None) or getattr(error, "allowed", None) or ())

    before = _code_before(source, position)
    before_line = before.count("\n") + 1

    if "SEMICOLON" in expected and before and (at_end or before_line < line):
        return Problem("I think a ; is missing at the end of this line.", path, before_line,
                       len(before.split("\n")[-1]) + 1)
    if "SEMICOLON" in expected and token is not None and token.type == "NAME":
        return Problem(f'I think a ; is missing before "{text}".', path, line, column, len(text))
    if at_end:
        return Problem("The program ends too early. Is a } or a ) missing?", path, before_line)
    if text in ("and", "or"):
        return Problem("You mixed \"and\" with \"or\". Add parentheses to show what belongs together.",
                       path, line, column, len(text))

    bad_line = lines[line - 1] if 0 < line <= len(lines) else ""
    words = re.findall(r"[^\W\d]\w*", re.sub(r'"(?:\\.|[^"\\])*"', "", bad_line))
    hint = next((h for h in (did_you_mean(w, KEYWORDS) for w in words if w not in KEYWORDS and len(w) > 1) if h), None)
    if re.search(r"\b(set|keep|for_each|define)\s+$", source[:position]) and text in KEYWORDS:
        return Problem(f'"{text}" is a word the language already uses, so it can\'t be a name.',
                       path, line, column, len(text))
    if isinstance(error, UnexpectedCharacters) and text == '"':
        return Problem('This text is missing its closing ".', path, line, column)
    if isinstance(error, UnexpectedToken) or isinstance(error, UnexpectedCharacters):
        return Problem(f'I didn\'t expect "{text}" here.', path, line, column, len(text), hint)
    return Problem("I couldn't read this.", path, line, column, hint=hint)
