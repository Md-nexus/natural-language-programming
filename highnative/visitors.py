"""Each visitor's own values (keep_for_visitor), saved next to the program.

While someone is signed in the values belong to their account, not to the browser.
"""

import hashlib
import json
import os
import secrets

from . import accounts, runtime

LIMIT = 10_000   # visitors remembered; the oldest are forgotten first


class Visitor:
    def __init__(self, key):
        self.key = key                          # a scrambled form of the visitor's cookie
        self.token = secrets.token_hex(16)      # proves a click came from our own page
        self.version = 0                        # so an old tab can't press the wrong button
        self.messages = []                      # said by a button, shown on their next page
        self.said_at = None                     # where on it
        self.cookie = None                      # a new cookie still to be given to the browser


class Visitors:
    def __init__(self, path, starts):
        self.path, self.starts = path, starts   # starts: name -> makes the first value
        self.present = {}
        self.saved = {}
        self.accounts = path.with_name(path.name.removesuffix(".visitors.json") + ".accounts.json")
        if starts and path.exists():
            try:
                self.saved = json.loads(path.read_text(encoding="utf-8"))
            except (ValueError, OSError):
                raise runtime.Failure(f"I couldn't read the saved values in {path.name}.") from None

    def find(self, cookie):
        """Returns (visitor, new cookie or None). A cookie we didn't hand out is never used."""
        if cookie:
            key = hashlib.sha256(cookie.encode("utf-8", "replace")).hexdigest()
            if key in self.present:
                return self.present[key], None
            if key in self.saved or accounts.session(self.accounts, key):
                self.present[key] = Visitor(key)
                return self.present[key], None
        cookie = secrets.token_urlsafe(32)
        key = hashlib.sha256(cookie.encode()).hexdigest()
        while len(self.present) >= LIMIT:
            del self.present[next(iter(self.present))]
        self.present[key] = Visitor(key)
        return self.present[key], cookie

    def renew(self, visitor):
        """A new cookie, so one that was seen before signing in or out is worth nothing afterwards."""
        cookie = secrets.token_urlsafe(32)
        key = hashlib.sha256(cookie.encode()).hexdigest()
        old, visitor.key, visitor.cookie = visitor.key, key, cookie
        self.present.pop(old, None)
        self.present[key] = visitor

    def _place(self, visitor):
        """Where this visitor's values are saved."""
        account = accounts.session(self.accounts, visitor.key)
        return f"account:{account}" if account else visitor.key

    def hand_over(self, key, account):
        """What a guest had goes to the account they signed in to, unless it has its own."""
        place = f"account:{account}"
        if key in self.saved:
            values = self.saved.pop(key)
            self.saved.setdefault(place, values)
            self._write()

    def forget(self, place):
        if self.saved.pop(place, None) is not None:
            self._write()

    def load(self, visitor, namespace):
        if not self.starts:
            return
        # The second look finds values saved before they were kept by account.
        kept = self.saved.get(self._place(visitor), self.saved.get(visitor.key, {}))
        for name, start in self.starts.items():
            namespace[f"v_{name}"] = runtime._unpack(kept[name]) if name in kept else start()

    def save(self, visitor, namespace):
        if not self.starts:
            return
        values = {name: runtime._pack(namespace[f"v_{name}"]) for name in self.starts}
        place = self._place(visitor)
        old = self.saved.get(place)
        if values == old or (old is None and values == {n: runtime._pack(s()) for n, s in self.starts.items()}):
            return
        self.saved[place] = values
        if place != visitor.key:
            self.saved.pop(visitor.key, None)
        guests = [k for k in self.saved if not k.startswith("account:")]
        for key in guests[:max(0, len(guests) - LIMIT)]:
            del self.saved[key]
        self._write()

    def _write(self):
        temporary = self.path.with_name(self.path.name + ".new")
        try:
            temporary.write_text(json.dumps(self.saved, ensure_ascii=False), encoding="utf-8")
            os.replace(temporary, self.path)
        except OSError:
            raise runtime.Failure("I couldn't save. Is the disk full, or the folder read-only?") from None
