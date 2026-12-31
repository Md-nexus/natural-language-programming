"""The everyday toolkit: maths, text, lists, maps, files and the web (rulebook, "Built-in actions")."""

import builtins
import csv
import datetime
import importlib
import io
import itertools
import json
import math
import os
import re
import sqlite3
import subprocess
import sys
import zoneinfo
import time
import types
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from . import runtime as rt

folder = Path(".")          # the program's folder; files stay inside it
_problem = ""
_kind = "other"

# Writing is limited to data files, so a program can't overwrite code or saved values.
WRITABLE = {".txt", ".csv", ".json", ".md", ".log"}
LIMIT = 5_000_000           # most bytes read from a web address


def _number(value, what):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise rt.Failure(f"{what} needs a number, not {rt.words(value)}.")
    return value


def _list(value, what):
    if not isinstance(value, list):
        raise rt.Failure(f"{what} needs a list, not {rt.kind(value)}.")
    return value


def _text(value, what):
    return rt._text(value, what)


def _tidy(number):
    return int(number) if isinstance(number, float) and number.is_integer() else number


# ---- Python's library ----

def _from_python(value):
    """Turns an answer from Python into a value High Native knows how to show and use."""
    if value is None or isinstance(value, (bool, int, str, datetime.date)):
        return value
    if isinstance(value, float):
        return _tidy(value)
    if isinstance(value, dict):
        return rt.make_map([(_from_python(k), _from_python(v)) for k, v in value.items()])
    if isinstance(value, (set, frozenset)):
        return rt.Unique([_from_python(item) for item in value])
    if isinstance(value, (list, tuple, range, map, filter, zip)):
        return [_from_python(item) for item in value]
    return str(value)


def use_python(name, inputs=None):
    """use_python("statistics.median", [[3, 1, 2]]) calls anything Python can import."""
    name = _text(name, "use_python")
    parts = name.split(".")
    found = None
    for cut in range(len(parts) - 1, 0, -1):
        try:
            found = importlib.import_module(".".join(parts[:cut]))
        except ImportError:
            continue
        for part in parts[cut:]:
            found = getattr(found, part, None)
        break
    if found is None:
        found = getattr(builtins, name, None)
    if found is None:
        raise rt.Failure(f"Python has nothing called {name}.")
    if not callable(found):
        return _from_python(found)
    try:
        answer = found(*([] if inputs is None else _list(inputs, "use_python")))
    except Exception as error:
        raise rt.Failure(f"{name} didn't work: {error}") from None
    return _from_python(answer)


# ---- maths -----------------------------------------------------------------

def remainder(number, by):
    if _number(by, "remainder") == 0:
        raise rt.Failure("You can't divide by zero.", "maths")
    return _number(number, "remainder") % by


def round_number(number, places=0):
    places = rt._whole(places, "round_number")
    if isinstance(number, rt.Money):
        return rt.Money(number.currency, round(number.amount, places))
    return _tidy(float(round(_number(number, "round_number"), places)))


def round_down(number):
    return math.floor(_number(number, "round_down"))


def round_up(number):
    return math.ceil(_number(number, "round_up"))


def absolute(number):
    return abs(_number(number, "absolute"))


def square_root(number):
    if _number(number, "square_root") < 0:
        raise rt.Failure("A number below zero has no square root.")
    return _tidy(math.sqrt(number))


def power(number, to):
    _number(number, "power")
    _number(to, "power")
    try:
        result = float(number) ** to
    except (OverflowError, ZeroDivisionError):
        raise rt.Failure("That power can't be worked out.") from None
    if isinstance(result, complex) or not math.isfinite(result):
        raise rt.Failure("That power can't be worked out.")
    if isinstance(number, int) and isinstance(to, int) and to >= 0:
        return number ** to
    return _tidy(result)


def sum_of(items):
    total = 0
    for index, item in enumerate(_list(items, "sum_of")):
        total = item if index == 0 else rt.plus(total, item)
    return total


def _extreme(items, what, better):
    if not _list(items, what):
        return None
    best = items[0]
    for item in items[1:]:
        if better(item, best):
            best = item
    return best


def largest(items):
    return _extreme(items, "largest", rt.is_more_than)


def smallest(items):
    return _extreme(items, "smallest", rt.is_less_than)


# ---- text ------------------------------------------------------------------

def uppercase(text):
    return _text(text, "uppercase").upper()


def capitalise(text):
    text = _text(text, "capitalise")
    return text[:1].upper() + text[1:]


def split_text(text, by):
    if not _text(by, "split_text"):
        raise rt.Failure('split_text needs something to split by, such as " ".')
    return _text(text, "split_text").split(by)


def join_text(items, by):
    return _text(by, "join_text").join(rt.words(i) for i in _list(items, "join_text"))


def replace_text(text, find, replacement):
    if not _text(find, "replace_text"):
        raise rt.Failure("replace_text needs something to find.")
    return _text(text, "replace_text").replace(find, _text(replacement, "replace_text"))


def starts_with(text, start):
    return _text(text, "starts_with").startswith(_text(start, "starts_with"))


def ends_with(text, end):
    return _text(text, "ends_with").endswith(_text(end, "ends_with"))


def to_text(value):
    return rt.words(value)


def to_number(text):
    typed = _text(text, "to_number").strip()
    for reader in (int, float):
        try:
            value = reader(typed)
        except ValueError:
            continue
        if math.isfinite(value):
            return value
    raise rt.Failure(f'"{text}" is not a number.')


# ---- lists and maps --------------------------------------------------------

def numbers(start, end):
    start, end = rt._whole(start, "numbers"), rt._whole(end, "numbers")
    if abs(end - start) >= 1_000_000:
        raise rt.Failure("numbers can make at most a million at a time.")
    step = 1 if end >= start else -1
    return list(range(start, end + step, step))


def part_of(value, start, end):
    """Places count from 1, and both ends are included."""
    if not isinstance(value, (list, str)):
        raise rt.Failure(f"part_of needs a list or text, not {rt.kind(value)}.")
    start, end = rt._whole(start, "part_of"), rt._whole(end, "part_of")
    return value[max(start, 1) - 1:max(end, 0)]


def position_of(item, items):
    if isinstance(items, str):
        return items.find(_text(item, "position_of")) + 1 or None
    for number, other in enumerate(_list(items, "position_of"), 1):
        if rt.is_(other, item):
            return number
    return None


def reverse(items):
    _list(items, "reverse").reverse()


def copy_of(value):
    if isinstance(value, (list, dict)):
        return value.copy()
    return value


def keys_of(value):
    if not isinstance(value, dict):
        raise rt.Failure(f"keys_of needs a map, not {rt.kind(value)}.")
    return list(value)


def values_of(value):
    if not isinstance(value, dict):
        raise rt.Failure(f"values_of needs a map, not {rt.kind(value)}.")
    return list(value.values())


# ---- files -----------------------------------------------------------------

def _file(name, writing=False):
    path = (folder / _text(name, "A file name")).resolve()
    if folder not in path.parents:
        raise rt.Failure("Files need to be in your program's folder.", "file")
    if writing and (path.suffix.lower() not in WRITABLE
                    or path.name.endswith((".kept.json", ".visitors.json"))):
        raise rt.Failure(f"I can only write data files ({', '.join(sorted(WRITABLE))}).")
    return path


def read_file(name):
    try:
        return _file(name).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        raise rt.Failure(f'I couldn\'t read the file "{name}".', "file") from None


def _write(name, text, mode):
    try:
        with _file(name, writing=True).open(mode, encoding="utf-8") as file:
            file.write(rt.words(text))
    except OSError:
        raise rt.Failure(f'I couldn\'t write the file "{name}".', "file") from None


def write_file(name, text):
    _write(name, text, "w")


def add_to_file(name, text):
    _write(name, rt.words(text) + "\n", "a")


def file_exists(name):
    return _file(name).is_file()


# ---- data and the web ------------------------------------------------------

def to_json(value):
    def plain(item):
        if isinstance(item, (list, tuple, rt.Unique)):
            return [plain(i) for i in item]
        if isinstance(item, dict):
            return {rt.words(k): plain(v) for k, v in item.items()}
        return item if item is None or isinstance(item, (bool, int, float, str)) else rt.words(item)

    return json.dumps(plain(value), ensure_ascii=False)


def from_json(text):
    try:
        return json.loads(_text(text, "from_json"))
    except ValueError:
        raise rt.Failure("That text is not JSON.") from None


def _web(address, data=None, headers=None):
    address = _text(address, "A web address")
    if urllib.parse.urlsplit(address).scheme not in ("http", "https"):
        raise rt.Failure("A web address starts with http:// or https://.")
    if headers is not None and not isinstance(headers, dict):
        raise rt.Failure("headers needs to be a map.")
    sent = {rt.words(k): rt.words(v) for k, v in (headers or {}).items()}
    if data is not None:
        sent.setdefault("Content-Type", "application/json")
        data = to_json(data).encode("utf-8")
    try:
        request = urllib.request.Request(address, data=data, headers=sent)
        with urllib.request.urlopen(request, timeout=20) as reply:
            body = reply.read(LIMIT + 1)
    except (urllib.error.URLError, OSError, ValueError):
        raise rt.Failure(f"I couldn't reach {address}.", "web") from None
    if len(body) > LIMIT:
        raise rt.Failure("That reply is too big.")
    return body.decode("utf-8", "replace")


def get_web(address, headers=None):
    return _web(address, headers=headers)


def send_web(address, data, headers=None):
    return _web(address, data=data, headers=headers)


# ---- time and problems -----------------------------------------------------

def wait(seconds):
    if not 0 <= _number(seconds, "wait") <= 3600:
        raise rt.Failure("wait takes from 0 to 3600 seconds.")
    time.sleep(seconds)


def fail(message, kind="other"):
    raise rt.Failure(rt.words(message), rt.words(kind))


def problem_kind():
    return _kind


def remember(error):
    global _problem, _kind
    _kind = getattr(error, "kind", "other")
    _problem = str(error) if isinstance(error, rt.Failure) else "Something went wrong."


def problem_message():
    return _problem


# ---- patterns in text ------------------------------------------------------

def _pattern(pattern):
    try:
        return re.compile(_text(pattern, "A pattern"))
    except re.error as error:
        raise rt.Failure(f"I can't read that pattern: {error}.") from None


def find_pattern(text, pattern):
    return [m.group(0) for m in _pattern(pattern).finditer(_text(text, "find_pattern"))]


def has_pattern(text, pattern):
    return _pattern(pattern).search(_text(text, "has_pattern")) is not None


def replace_pattern(text, pattern, new):
    new = _text(new, "replace_pattern")
    return _pattern(pattern).sub(lambda match: new, _text(text, "replace_pattern"))


# ---- times and zones -------------------------------------------------------

def _zone(name):
    try:
        return zoneinfo.ZoneInfo(_text(name, "A time zone"))
    except (zoneinfo.ZoneInfoNotFoundError, ValueError):
        raise rt.Failure(f'I don\'t know the time zone "{name}". Write one such as "Africa/Lagos".') from None


def time_in(zone):
    return datetime.datetime.now(_zone(zone)).replace(second=0, microsecond=0)


def make_time(text, zone=None):
    try:
        moment = datetime.datetime.fromisoformat(_text(text, "make_time"))
    except ValueError:
        raise rt.Failure(f'I can\'t read "{text}" as a time. Write it like "2027-01-05 14:30".') from None
    return moment if zone is None else moment.replace(tzinfo=_zone(zone))


def in_zone(moment, zone):
    if not isinstance(moment, datetime.datetime) or moment.tzinfo is None:
        raise rt.Failure("in_zone needs a time that has a zone, such as from time_in or make_time.")
    return moment.astimezone(_zone(zone))


# ---- other programs --------------------------------------------------------

program_arguments = []


def program_inputs():
    return list(program_arguments)


def run_program(name, inputs=None):
    command = [_text(name, "run_program")]
    command += [rt.words(i) for i in _list([] if inputs is None else inputs, "run_program")]
    try:
        done = subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=60)
    except FileNotFoundError:
        raise rt.Failure(f'I can\'t find a program called "{name}".') from None
    except (OSError, subprocess.TimeoutExpired) as error:
        raise rt.Failure(f'"{name}" could not finish: {error}') from None
    if done.returncode:
        raise rt.Failure(f'"{name}" failed: {done.stderr.strip() or done.returncode}')
    return done.stdout.rstrip("\n")


# ---- databases -------------------------------------------------------------

def run_sql(file, command, values=None):
    path = (folder / _text(file, "run_sql")).resolve()
    if folder not in path.parents or path.suffix.lower() != ".db":
        raise rt.Failure("A database is a .db file in your program's folder.")
    values = _list([] if values is None else values, "run_sql")
    values = [rt.words(v) if not isinstance(v, (int, float, str, type(None))) else v for v in values]
    try:
        connection = sqlite3.connect(path, timeout=10)
        try:
            with connection:
                cursor = connection.execute(_text(command, "run_sql"), values)
                names = [c[0] for c in cursor.description or []]
                return [dict(zip(names, row)) for row in cursor.fetchall()]
        finally:
            connection.close()
    except (sqlite3.Error, sqlite3.Warning) as error:
        raise rt.Failure(f"The database said: {error}.", "database") from None


# ---- more text, lists and files --------------------------------------------

def format_number(number, places):
    if isinstance(number, rt.Money):
        raise rt.Failure("format_number needs a number. Money already shows two places.")
    places = rt._whole(places, "format_number")
    return f"{_number(number, 'format_number'):,.{min(max(places, 0), 20)}f}"


def pad_text(text, to):
    return rt.words(text).ljust(min(rt._whole(to, "pad_text"), 10_000))


def lines_of(text):
    return _text(text, "lines_of").splitlines()


def _place(items, place, what, extra=0):
    place = rt._whole(place, what)
    if not 1 <= place <= len(_list(items, what)) + extra:
        raise rt.Failure(f"There is no place {place} in that list.")
    return place - 1


def insert_item(items, place, item):
    items.insert(_place(items, place, "insert_item", 1), item)


def remove_at(items, place):
    return items.pop(_place(items, place, "remove_at"))


def whole_divide(number, by):
    if _number(by, "whole_divide") == 0:
        raise rt.Failure("You can't divide by zero.", "maths")
    return _tidy(_number(number, "whole_divide") // by)


def unique_items(items):
    found = []
    for item in _list(items, "unique_items"):
        if not any(rt.is_(item, other) for other in found):
            found.append(item)
    return found


def list_files(inside=None):
    where = folder if inside is None else _file(inside)
    if not where.is_dir():
        raise rt.Failure(f'There is no folder called "{inside}".', "file")
    return sorted(p.name for p in where.iterdir() if p.is_file() and not p.name.startswith("."))


def make_folder(name):
    try:
        _file(name).mkdir(parents=True, exist_ok=True)
    except OSError:
        raise rt.Failure(f'I couldn\'t make the folder "{name}".', "file") from None


def delete_file(name):
    try:
        _file(name, writing=True).unlink()
    except OSError:
        raise rt.Failure(f'I couldn\'t delete the file "{name}".', "file") from None


def read_csv(name):
    return [row for row in csv.reader(io.StringIO(read_file(name)))]


def write_csv(name, rows):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    for row in _list(rows, "write_csv"):
        writer.writerow([rt.words(cell) for cell in (row if isinstance(row, list) else [row])])
    _write(name, out.getvalue(), "w")


def environment_value(name):
    return os.environ.get(_text(name, "environment_value"))


# ---- actions applied to lists ----------------------------------------------

def _each(items, what):
    if not isinstance(items, (list, tuple, dict, rt.Unique, types.GeneratorType)):
        raise rt.Failure(f"{what} needs a list, not {rt.kind(items)}.")
    return items


def change_each(items, action):
    return [rt.call(action, "with", item) for item in _each(items, "change_each")]


def keep_only(items, where):
    return [item for item in _each(items, "keep_only") if rt.truth(rt.call(where, "where", item))]


def find_first(items, where):
    return next((item for item in _each(items, "find_first") if rt.truth(rt.call(where, "where", item))), None)


def combine(items, action, start=None):
    items = iter(_each(items, "combine"))
    total = next(items, None) if start is None else start
    for item in items:
        total = rt.call(action, "with", total, item)
    return total


def sort_by(items, by):
    keyed = [(rt.call(by, "by", item), item) for item in _each(items, "sort_by")]
    first = keyed[0][0] if keyed else None
    for key, _ in keyed:
        if isinstance(first, str):
            _text(key, "sort_by")
        else:
            rt._ordered(first, key)

    def order(pair):
        key = pair[0]
        return key.casefold() if isinstance(key, str) else getattr(key, "amount", key)

    return [item for _, item in sorted(keyed, key=order)]


def first_items(items, count):
    count = rt._whole(count, "first_items")
    return list(itertools.islice(_each(items, "first_items"), max(count, 0)))


# ---- sets and fixed groups -------------------------------------------------

def unique_set(items=None):
    return rt.Unique([] if items is None else _each(items, "unique_set"))


def fixed_group(items):
    return tuple(_each(items, "fixed_group"))


def items_in_both(first, second):
    other = rt.Unique(_each(second, "items_in_both"))
    return rt.Unique(i for i in _each(first, "items_in_both") if i in other)


def items_in_either(first, second):
    return rt.Unique([*_each(first, "items_in_either"), *_each(second, "items_in_either")])


def items_only_in(first, without):
    other = rt.Unique(_each(without, "items_only_in"))
    return rt.Unique(i for i in _each(first, "items_only_in") if i not in other)


# ---- tests, more maths, more maps ------------------------------------------

def check_that(condition, message="A check did not pass."):
    if not rt.truth(condition):
        raise rt.Failure(rt.words(message), "check")


def logarithm(number, base=None):
    try:
        value = math.log(_number(number, "logarithm")) if base is None else math.log(number, _number(base, "logarithm"))
        return _tidy(round(value, 12))
    except (ValueError, ZeroDivisionError):
        raise rt.Failure("That logarithm can't be worked out.", "maths") from None


def sine(degrees):
    return _tidy(round(math.sin(math.radians(_number(degrees, "sine"))), 12))


def cosine(degrees):
    return _tidy(round(math.cos(math.radians(_number(degrees, "cosine"))), 12))


def tangent(degrees):
    return _tidy(round(math.tan(math.radians(_number(degrees, "tangent"))), 12))


def pi():
    return math.pi


def bits_and(number, other):
    return rt._whole(number, "bits_and") & rt._whole(other, "bits_and")


def bits_or(number, other):
    return rt._whole(number, "bits_or") | rt._whole(other, "bits_or")


def bits_one_only(number, other):
    return rt._whole(number, "bits_one_only") ^ rt._whole(other, "bits_one_only")


def _shift_size(by):
    by = rt._whole(by, "shift")
    if not 0 <= by <= 10_000:
        raise rt.Failure("A shift goes from 0 to 10000.", "maths")
    return by


def shift_left(number, by):
    return rt._whole(number, "shift_left") << _shift_size(by)


def shift_right(number, by):
    return rt._whole(number, "shift_right") >> _shift_size(by)


def merge_maps(first, other):
    if not isinstance(first, dict) or not isinstance(other, dict):
        raise rt.Failure("merge_maps needs two maps.")
    return {**first, **other}


def pair_up(first, other):
    return [list(pair) for pair in zip(_each(first, "pair_up"), _each(other, "pair_up"))]


def count_of(item, items):
    if isinstance(items, str):
        return items.count(_text(item, "count_of"))
    return sum(1 for other in _each(items, "count_of") if rt.is_(other, item))


def is_number(text):
    try:
        to_number(text)
    except rt.Failure:
        return False
    return True


from .window import (window_box, window_button, window_circle, window_clear, window_close, window_every,  # noqa: E402
                     window_label, window_line, window_on_click, window_on_key, window_open, window_rectangle,
                     window_set, window_show, window_text, window_value)
from .accounts import change_password, delete_account, reset_password, send_reset_code, sign_in, sign_out, sign_up, signed_in_name  # noqa: E402
from .mail import send_email  # noqa: E402
from .payments import start_payment, take_payment  # noqa: E402
from .shapes import box_shape, curve_shape, show_3d, wheel_shape  # noqa: E402
from .web import address_value, colour_grid, go_to_website  # noqa: E402
