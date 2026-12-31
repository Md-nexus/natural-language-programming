"""What a translated program calls while it runs."""

import calendar
import datetime
import getpass
import hashlib
import hmac
import importlib.util
import inspect
import types
import json
import math
import os
import random
import secrets
import sys
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction

MONTHS = ("January February March April May June July August September October November December").split()


class Failure(Exception):
    """Something that went wrong while running. try / if_it_fails can catch it."""

    def __init__(self, message, kind="other"):
        super().__init__(message)
        self.kind = kind


def problem_is(error, wanted):
    return getattr(error, "kind", "other") == words(wanted)


class Unique:
    """A set: each item once, kept in the order it arrived."""

    def __init__(self, items=()):
        self.data = {}
        for item in items:
            self.add(item)

    @staticmethod
    def key(item):
        if isinstance(item, (list, dict, Unique, Duration, Thing)):
            raise Failure(f"A set can't hold {kind(item)}.")
        return isinstance(item, bool), item

    def add(self, item):
        self.data.setdefault(self.key(item), item)

    def discard(self, item):
        self.data.pop(self.key(item), None)

    def __contains__(self, item):
        return self.key(item) in self.data

    def __iter__(self):
        return iter(list(self.data.values()))

    def __len__(self):
        return len(self.data)

    def __eq__(self, other):
        return isinstance(other, Unique) and self.data.keys() == other.data.keys()

    def copy(self):
        return Unique(self)


def call(action, name, /, *values):
    """Runs an action that is being held in a name."""
    if not callable(action):
        raise Failure(f'"{name}" holds {kind(action)}, not an action.')
    try:
        inspect.signature(action).bind(*values)
    except TypeError:
        raise Failure(f'Check the inputs given to "{name}".') from None
    return action(*values)


# These are not failures, so they derive from BaseException and try never catches them.
class Stop(BaseException):
    pass


class Skip(BaseException):
    pass


class End(BaseException):
    pass


class Asked(BaseException):
    """A question was asked while testing, when nobody is there to answer."""


testing = False
MISSING = object()   # an optional input that was not given


class Thing:
    """A value of one of your own kinds."""

    def __init__(self, name, fields, methods):
        self.name, self.fields, self.methods = name, fields, methods


def set_field(thing, name, value):
    if not isinstance(thing, Thing):
        raise Failure(f"I can't change .{name} on {kind(thing)}.")
    if name not in thing.fields:
        raise Failure(f"A {thing.name} has no .{name}.")
    old, new = kind(thing.fields[name]), kind(value)
    if "nothing" not in (old, new) and old != new:
        raise Failure(f'"{name}" holds {old}, so it can\'t be given {new}.')
    thing.fields[name] = value


def method(thing, _method_name, /, *values, **named):
    if not isinstance(thing, Thing) or _method_name not in thing.methods:
        what = f"a {thing.name}" if isinstance(thing, Thing) else kind(thing)
        raise Failure(f'There is no action called "{_method_name}" on {what}.')
    try:
        return thing.methods[_method_name](thing, *values, **named)
    except TypeError:
        raise Failure(f'Check the inputs given to "{_method_name}".') from None


def several(value, count):
    if not isinstance(value, list) or len(value) != count:
        raise Failure(f"I need {count} values here, but got {words(value)}.")
    return value


def together(jobs):
    """Runs each job at the same time and gives the answers in order."""
    with ThreadPoolExecutor(max_workers=16) as pool:
        running = [pool.submit(job) for job in jobs]
        return [job.result() for job in running]


class Money:
    def __init__(self, currency, amount):
        self.currency = currency
        self.amount = Fraction(amount)

    def __eq__(self, other):
        return isinstance(other, Money) and (self.currency, self.amount) == (other.currency, other.amount)

    def __hash__(self):
        return hash((self.currency, self.amount))

    def __str__(self):
        cents = math.floor(abs(self.amount) * 100 + Fraction(1, 2))
        whole, part = divmod(cents, 100)
        sign = "-" if self.amount < 0 and cents else ""
        return f"{sign}{self.currency}{whole}" + (f".{part:02d}" if part else "")


class Duration:
    def __init__(self, amount, unit):
        self.amount, self.unit = amount, unit

    def __str__(self):
        return f"{self.amount} {self.unit}{'' if self.amount == 1 else 's'}"


def kind(value):
    if value is None:
        return "nothing"
    if isinstance(value, bool):
        return "yes or no"
    if isinstance(value, (int, float)):
        return "a number"
    if isinstance(value, str):
        return "text"
    if isinstance(value, Money):
        return f"money in {value.currency}"
    if isinstance(value, list):
        return "a list"
    if isinstance(value, dict):
        return "a map"
    if isinstance(value, datetime.date):
        return "a date"
    if isinstance(value, Duration):
        return "a length of time"
    if isinstance(value, Thing):
        return f"a {value.name}"
    if isinstance(value, Unique):
        return "a set"
    if isinstance(value, tuple):
        return "a fixed group"
    if isinstance(value, types.GeneratorType):
        return "values given one at a time"
    if callable(value):
        return "an action"
    return "something else"


def _inside(value):
    """A list or map held in another one keeps its brackets, so you can tell where it ends."""
    if isinstance(value, (list, tuple, Unique)):
        return f"[{words(value)}]"
    if isinstance(value, dict):
        return "{" + words(value) + "}"
    return words(value)


def words(value):
    """How a value reads on screen."""
    if value is None:
        return "nothing"
    if isinstance(value, Thing):
        return f"{value.name} ({words(value.fields)})"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, (list, tuple, Unique)):
        return ", ".join(_inside(v) for v in value)
    if isinstance(value, types.GeneratorType):
        return "values given one at a time"
    if callable(value):
        return "an action"
    if isinstance(value, dict):
        return ", ".join(f"{words(k)}: {_inside(v)}" for k, v in value.items())
    if isinstance(value, datetime.datetime):
        return f"{words(value.date())}, {value:%H:%M}"
    if isinstance(value, datetime.date):
        return f"{value.day} {MONTHS[value.month - 1]} {value.year}"
    return str(value)


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _whole(value, what):
    if not _number(value) or value != int(value):
        raise Failure(f"{what} needs a whole number, not {words(value)}.")
    return int(value)


def money(currency, amount):
    return Money(currency, Fraction(amount))


def same(kinds, name, value):
    """A name keeps one kind of value (rule 16)."""
    new = kind(value)
    if new != "nothing":
        old = kinds.setdefault(name, new)
        if old != new:
            raise Failure(f'"{name}" holds {old}, so it can\'t be given {new}.')
    return value


def truth(value):
    if not isinstance(value, bool):
        raise Failure(f"I need yes or no here, but got {kind(value)}.")
    return value


# ---- maths -----------------------------------------------------------------

def _shift(date, duration, direction):
    amount = _whole(duration.amount, "Date maths") * direction
    try:
        if duration.unit in ("second", "minute", "hour"):
            if not isinstance(date, datetime.datetime):
                raise Failure(f'A date has no time of day. Add {duration.unit}s to a time, such as "now".')
            step = datetime.timedelta(**{duration.unit + "s": amount})
            if date.tzinfo is None:
                return date + step
            return (date.astimezone(datetime.timezone.utc) + step).astimezone(date.tzinfo)
        if duration.unit in ("day", "week"):
            return date + datetime.timedelta(days=amount * (7 if duration.unit == "week" else 1))
        months = amount * (12 if duration.unit == "year" else 1)
        year, month = divmod(date.year * 12 + date.month - 1 + months, 12)
        day = min(date.day, calendar.monthrange(year, month + 1)[1])
        return date.replace(year=year, month=month + 1, day=day)
    except (OverflowError, ValueError):
        raise Failure("That date is too far away to work out.") from None


def plus(a, b):
    used, answer = _own(a, "plus", b)
    if used:
        return answer
    if _number(a) and _number(b):
        return a + b
    if isinstance(a, str) and isinstance(b, str):
        return a + b
    if isinstance(a, Money) and isinstance(b, Money):
        return Money(_one_currency(a, b), a.amount + b.amount)
    if isinstance(a, datetime.date) and isinstance(b, Duration):
        return _shift(a, b, 1)
    if isinstance(a, datetime.date):
        raise Failure('Name the unit when adding to a date, such as "today + 3 days".')
    raise Failure(f"I can't add {kind(a)} and {kind(b)}.")


def minus(a, b):
    used, answer = _own(a, "minus", b)
    if used:
        return answer
    if _number(a) and _number(b):
        return a - b
    if isinstance(a, Money) and isinstance(b, Money):
        return Money(_one_currency(a, b), a.amount - b.amount)
    if isinstance(a, datetime.date) and isinstance(b, Duration):
        return _shift(a, b, -1)
    raise Failure(f"I can't take {kind(b)} away from {kind(a)}.")


def times(a, b):
    used, answer = _own(a, "times", b)
    if used:
        return answer
    if _number(a) and _number(b):
        return a * b
    if isinstance(a, Money) and _number(b):
        return Money(a.currency, a.amount * Fraction(str(b)))
    if _number(a) and isinstance(b, Money):
        return Money(b.currency, b.amount * Fraction(str(a)))
    for text, count in ((a, b), (b, a)):
        if isinstance(text, str) and _number(count):
            return text * max(_whole(count, "How many times to repeat text"), 0)
    raise Failure(f"I can't multiply {kind(a)} by {kind(b)}.")


def divide(a, b):
    used, answer = _own(a, "divide", b)
    if used:
        return answer
    if (_number(b) and b == 0) or (isinstance(b, Money) and b.amount == 0):
        raise Failure("You can't divide by zero.", "maths")
    if _number(a) and _number(b):
        return a / b
    if isinstance(a, Money) and _number(b):
        return Money(a.currency, a.amount / Fraction(str(b)))
    if isinstance(a, Money) and isinstance(b, Money):
        _one_currency(a, b)
        return float(a.amount / b.amount)
    raise Failure(f"I can't divide {kind(a)} by {kind(b)}.")


def negative(a):
    if _number(a):
        return -a
    if isinstance(a, Money):
        return Money(a.currency, -a.amount)
    raise Failure(f"I can't put a minus sign on {kind(a)}.")


def duration(amount, unit):
    if not _number(amount):
        raise Failure(f"I need a number before \"{unit}\".")
    return Duration(amount, unit.rstrip("s"))


def _one_currency(a, b):
    if a.currency != b.currency:
        raise Failure(f"I can't mix {a.currency} and {b.currency}.")
    return a.currency


# ---- comparing -------------------------------------------------------------

def _own(a, word, b):
    """Your own kind of thing says what a sign means by having an action with that word."""
    if isinstance(a, Thing) and word in a.methods:
        return True, method(a, word, b)
    return False, None


def is_(a, b):
    used, answer = (False, None) if b is None else _own(a, "equals", b)
    if used:
        return bool(answer)
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    return a == b


def is_not(a, b):
    return not is_(a, b)


def _ordered(a, b):
    if _number(a) and _number(b):
        return a, b
    if isinstance(a, Money) and isinstance(b, Money):
        _one_currency(a, b)
        return a.amount, b.amount
    if kind(a) == kind(b) == "a date" and type(a) is type(b):
        return a, b
    raise Failure(f"I can't compare {kind(a)} with {kind(b)}.")


def is_more_than(a, b):
    used, answer = _own(b, "less_than", a)
    if used:
        return bool(answer)
    a, b = _ordered(a, b)
    return a > b


def is_less_than(a, b):
    used, answer = _own(a, "less_than", b)
    if used:
        return bool(answer)
    a, b = _ordered(a, b)
    return a < b


def is_at_least(a, b):
    used, answer = _own(a, "less_than", b)
    if used:
        return not answer
    a, b = _ordered(a, b)
    return a >= b


def is_at_most(a, b):
    used, answer = _own(b, "less_than", a)
    if used:
        return not answer
    a, b = _ordered(a, b)
    return a <= b


def contains(a, b):
    if isinstance(a, (list, tuple)):
        return any(is_(item, b) for item in a)
    if isinstance(a, Unique):
        return b in a
    if isinstance(a, str) and isinstance(b, str):
        return b in a
    raise Failure(f"\"contains\" looks inside a list or text, not {kind(a)}.")


# ---- lists and maps --------------------------------------------------------

def _place(items, key):
    """Places count from 1. A negative place counts from the end, so -1 is the last."""
    number = _whole(key, "A place in a list")
    if not 1 <= abs(number) <= len(items):
        what, parts = ("text", "characters") if isinstance(items, str) else ("list", "items")
        raise Failure(f"The {what} has {len(items)} {parts}, so there is no number {number}.")
    return number - 1 if number > 0 else number


def lookup(container, key):
    if isinstance(container, dict):
        _check_key(key)
        return container.get(key)
    if isinstance(container, (list, tuple, str)):
        return container[_place(container, key)]
    raise Failure(f"I can only look things up in a list, a map or text, not {kind(container)}.")


def put(container, key, value):
    if isinstance(container, dict):
        _check_key(key)
        container[key] = value
    elif isinstance(container, list):
        container[_place(container, key)] = value
    else:
        raise Failure(f"I can only change entries of a list or a map, not {kind(container)}.")


def _check_key(key):
    if isinstance(key, (list, dict, Duration)):
        raise Failure(f"A map can't be looked up with {kind(key)}.")


def field(value, name):
    if isinstance(value, Thing) and name in value.fields:
        return value.fields[name]
    if isinstance(value, datetime.date):
        if name in ("year", "month", "day"):
            return getattr(value, name)
        if name == "weekday":
            return "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()[value.weekday()]
        if name in ("hour", "minute", "second") and isinstance(value, datetime.datetime):
            return getattr(value, name)
    if isinstance(value, dict):
        if name in value:
            return value[name]
        if name == "price":
            amounts = [v for v in value.values() if isinstance(v, Money)]
            if len(amounts) == 1:
                return amounts[0]
    if isinstance(value, Money) and name == "price":
        return value
    raise Failure(f"There is no .{name} on {words(value)}.")


def make_map(pairs):
    for key, _ in pairs:
        _check_key(key)
    return dict(pairs)


def items(value):
    if isinstance(value, (list, dict, tuple, Unique)):
        return list(value)
    if isinstance(value, types.GeneratorType):
        return value
    raise Failure(f"for_each goes through a list or a map, not {kind(value)}.")


def repeat_count(value):
    number = _whole(value, "repeat")
    if number < 0:
        raise Failure("repeat can't run a negative number of times.")
    return range(number)


def add(target, value):
    if isinstance(target, list):
        target.append(value)
        return target
    if isinstance(target, Unique):
        target.add(value)
        return target
    return plus(target, value)


def add_to_outside(target, value, name):
    if isinstance(target, Unique):
        return target.add(value)
    if not isinstance(target, list):
        raise Failure(f'To change the outside value, write "set outside {name} = {name} + ...;".')
    target.append(value)


def remove(value, container):
    if value is None:
        return
    if isinstance(container, Unique):
        container.discard(value)
    elif isinstance(container, dict):
        _check_key(value)
        container.pop(value, None)
    elif isinstance(container, list):
        for index, item in enumerate(container):
            if is_(item, value):
                del container[index]
                return
    else:
        raise Failure(f"I can only remove from a list or a map, not {kind(container)}.")


def count(value):
    if isinstance(value, (list, dict, tuple, Unique)):
        return len(value)
    hint = " Use count_characters for text." if isinstance(value, str) else ""
    raise Failure(f"count counts items in a list or map, not {kind(value)}.{hint}")


def _text(value, action):
    if not isinstance(value, str):
        raise Failure(f"{action} needs text, not {kind(value)}.")
    return value


def count_characters(value):
    return len(_text(value, "count_characters"))


def lowercase(value):
    return _text(value, "lowercase").lower()


def trim_spaces(value):
    return _text(value, "trim_spaces").strip()


def _sort(values, fits, what, reverse, key=None):
    if not isinstance(values, list) or not all(fits(v) for v in values):
        raise Failure(f"This sort puts a list of {what} in order.")
    values.sort(key=key, reverse=reverse)


def sort_a_to_z(values):
    _sort(values, lambda v: isinstance(v, str), "text", False, str.casefold)


def sort_z_to_a(values):
    _sort(values, lambda v: isinstance(v, str), "text", True, str.casefold)


def _sortable(values):
    if values and isinstance(values[0], Money):
        currency = values[0].currency
        return (lambda v: isinstance(v, Money) and v.currency == currency), (lambda v: v.amount)
    return _number, None


def sort_low_to_high(values):
    fits, key = _sortable(values if isinstance(values, list) else [])
    _sort(values, fits, "numbers", False, key)


def sort_high_to_low(values):
    fits, key = _sortable(values if isinstance(values, list) else [])
    _sort(values, fits, "numbers", True, key)


# ---- chance and dates ------------------------------------------------------

def random_number(low, high):
    low, high = _whole(low, "random_number"), _whole(high, "random_number")
    if low > high:
        raise Failure("random_number needs \"from\" to be no bigger than \"to\".")
    return random.randint(low, high)


def random_choice(values):
    if not isinstance(values, (list, dict)):
        raise Failure(f"random_choice picks from a list or a map, not {kind(values)}.")
    return random.choice(list(values)) if values else None


def today(offset=0):
    return datetime.date.today() + datetime.timedelta(days=offset)


def now():
    return datetime.datetime.now()


def date(text):
    parts = _text(text, "date").split()
    names = [m.lower() for m in MONTHS]
    try:
        day, month, year = parts
        return datetime.date(int(year), names.index(month.lower()) + 1, int(day))
    except ValueError:
        raise Failure(f'"{text}" is not a date. Write it like "5 March 2027".') from None


# ---- passwords -------------------------------------------------------------

def _scramble(password, salt):
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2 ** 14, r=8, p=1).hex()


def protect(password):
    salt = secrets.token_bytes(16)
    return f"protected:{salt.hex()}:{_scramble(_text(password, 'protect'), salt)}"


def matches(password, saved):
    if saved is None:
        return False
    parts = _text(saved, "matches").split(":")
    if len(parts) != 3 or parts[0] != "protected":
        raise Failure("matches needs a password made by protect.")
    return hmac.compare_digest(_scramble(_text(password, "matches"), bytes.fromhex(parts[1])), parts[2])


# ---- your own Python files --------------------------------------------------

_modules = {}


def from_python(path, name):
    if path not in _modules:
        spec = importlib.util.spec_from_file_location(f"hn_file_{len(_modules)}", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _modules[path] = module
    return getattr(_modules[path], name)


# ---- screen and keyboard ---------------------------------------------------

screen = None   # set while a web page is running


def show(value):
    if screen is not None:
        screen(value)
    elif isinstance(value, dict):
        for key, item in value.items():
            print(f"{words(key)}: {words(item)}")
    else:
        print(words(value))


def _read(question, secret=False):
    if screen is not None:
        raise Failure("A website can't wait for the keyboard. Use text_box and button instead.")
    if testing:
        raise Asked()
    prompt = words(question) + " "
    try:
        if secret and os.environ.get("HN_EDITOR"):
            prompt += "\x01"                        # tells the editor to hide what is typed
        if secret and sys.stdin.isatty():
            return getpass.getpass(prompt)
        return input(prompt)
    except EOFError:
        print()
        raise End() from None


def _characters(number):
    return f"{words(number)} character{'' if number == 1 else 's'}"


def ask(question, at_least=None, at_most=None, secret=False):
    while True:
        answer = _read(question, secret)
        if at_least is not None and len(answer) < at_least:
            print(f"Please type at least {_characters(at_least)}.")
        elif at_most is not None and len(answer) > at_most:
            print(f"Please type at most {_characters(at_most)}.")
        else:
            return answer


def ask_secret(question, at_least=None, at_most=None):
    return ask(question, at_least, at_most, secret=True)


def ask_number(question, at_least=None, at_most=None, whole=False):
    while True:
        typed = _read(question).strip()
        try:
            value = int(typed)
        except ValueError:
            try:
                value = float(typed)
            except ValueError:
                value = None
        if value is None or not math.isfinite(value) or (whole and not isinstance(value, int)):
            print(f"Please type a {'whole ' if whole else ''}number.")
        elif at_least is not None and value < at_least:
            print(f"Please type {words(at_least)} or more.")
        elif at_most is not None and value > at_most:
            print(f"Please type {words(at_most)} or less.")
        else:
            return value


def ask_whole_number(question, at_least=None, at_most=None):
    return ask_number(question, at_least, at_most, whole=True)


def ask_choice(question, choices):
    if not isinstance(choices, (list, dict)):
        raise Failure(f"ask_choice picks from a list or a map, not {kind(choices)}.")
    options = list(choices)
    if not options:
        print("There is nothing to choose from.")
        return None
    for number, option in enumerate(options, 1):
        print(f"  {number}. {words(option)}")
    while True:
        typed = _read(question).strip()
        for option in options:
            if words(option).casefold() == typed.casefold():
                return option
        if typed.isdecimal() and 1 <= int(typed) <= len(options):
            return options[int(typed) - 1]
        print("Please type one of the choices, or its number.")


def confirm(question):
    while True:
        typed = _read(words(question) + " (yes or no)").strip().lower()
        if typed in ("yes", "y"):
            return True
        if typed in ("no", "n"):
            return False
        print("Please type yes or no.")


# ---- kept values -----------------------------------------------------------

def _pack(value):
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, list):
        return [_pack(v) for v in value]
    if isinstance(value, Unique):
        return {"set": [_pack(v) for v in value]}
    if isinstance(value, tuple):
        return {"group": [_pack(v) for v in value]}
    if isinstance(value, dict):
        return {"map": [[_pack(k), _pack(v)] for k, v in value.items()]}
    if isinstance(value, Money):
        return {"money": [value.currency, str(value.amount)]}
    if isinstance(value, datetime.datetime):
        return {"datetime": value.isoformat()}
    if isinstance(value, datetime.date):
        return {"date": value.isoformat()}
    raise Failure(f"I can't save {kind(value)}.")


def _unpack(value):
    if isinstance(value, list):
        return [_unpack(v) for v in value]
    if not isinstance(value, dict):
        return value
    (tag, data), = value.items()
    if tag == "map":
        return {_unpack(k): _unpack(v) for k, v in data}
    if tag == "set":
        return Unique(_unpack(v) for v in data)
    if tag == "group":
        return tuple(_unpack(v) for v in data)
    if tag == "money":
        return Money(data[0], Fraction(data[1]))
    if tag == "datetime":
        return datetime.datetime.fromisoformat(data)
    return datetime.date.fromisoformat(data)


class Store:
    """Saved values for one program, in a file next to it."""

    def __init__(self, path):
        self.path = path
        self.current = {}
        self.saved = {}
        self.told = False
        if path.exists():
            try:
                self.saved = json.loads(path.read_text(encoding="utf-8"))
            except (ValueError, OSError):
                raise Failure(f"I couldn't read the saved values in {path.name}.") from None

    def keep(self, name, old_name, start):
        if name in self.saved or (old_name and old_name in self.saved):
            self.tell()
        if name in self.saved:
            return _unpack(self.saved[name])
        if old_name and old_name in self.saved:
            return _unpack(self.saved.pop(old_name))
        return start()

    def tell(self):
        """Says once, to a person at the screen, that saved values are in use."""
        if not self.told and sys.stdout.isatty():
            print(f"(Using what was saved last time. To start fresh, delete {self.path.name}.)",
                  file=sys.stderr, flush=True)
        self.told = True

    def watch(self, name, getter):
        self.current[name] = getter

    def save(self):
        if not self.current:
            return
        data = dict(self.saved)
        data.update({name: _pack(getter()) for name, getter in self.current.items()})
        if data == self.saved and self.path.exists():
            return
        temporary = self.path.with_name(self.path.name + ".new")
        try:
            temporary.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(temporary, self.path)
        except OSError:
            raise Failure("I couldn't save. Is the disk full, or the folder read-only?") from None
        self.saved = data
