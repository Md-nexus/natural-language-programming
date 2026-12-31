"""Runs a website on a host that keeps no files, such as Vercel.

Each visitor's values travel in their own signed cookie, so any copy of the server can
answer any click. Programs that save anything for everyone are refused.

    HN_COOKIE_KEY=... HN_PUBLIC_ADDRESS=https://example.com python -m highnative.vercel program.hn
"""

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sys
import tempfile
import zlib
from pathlib import Path

from . import runtime, web
from .visitors import Visitor

LIMIT = 3900   # browsers drop cookies much over 4000 characters
# Anything in the translated program that has to be saved on the server.
NEEDS_DISK = r"\b_store\.keep\(|lib\.(sign_\w+|signed_in_name|change_password|delete_account|send_reset_code|" \
             r"reset_password|start_payment|take_payment|run_sql|write_file|add_to_file|write_csv)\(|" \
             r"web\.(file_box|files_box)\("


class CookieVisitors:
    stateless = True

    def __init__(self, key, starts):
        self.key, self.starts = key.encode(), starts

    def _sign(self, body):
        return hmac.new(self.key, body.encode(), hashlib.sha256).hexdigest()

    def find(self, cookie):
        """Returns (visitor, None). A cookie we didn't sign is never used."""
        visitor, saved = Visitor("cookie"), {}
        body, _, proof = (cookie or "").partition(".")
        if proof and hmac.compare_digest(self._sign(body).encode(), proof.encode("utf-8", "replace")):
            state = json.loads(zlib.decompress(base64.urlsafe_b64decode(body)))
            saved = state["values"]
            visitor.token, visitor.version = state["token"], state["version"]
            visitor.messages = state["messages"]
            visitor.said_at = tuple(state["said_at"]) if state["said_at"] else None
        visitor.values = saved
        return visitor, None

    def pack(self, visitor):
        """The cookie that holds everything about this visitor."""
        for messages in (visitor.messages, []):     # very long messages are dropped, values never
            state = {"values": visitor.values, "token": visitor.token, "version": visitor.version,
                     "messages": messages, "said_at": visitor.said_at}
            body = base64.urlsafe_b64encode(zlib.compress(json.dumps(state).encode())).decode()
            cookie = f"{body}.{self._sign(body)}"
            if len(cookie) <= LIMIT:
                return cookie
        raise runtime.Failure("This website keeps too much for each visitor to fit in a cookie.")

    def load(self, visitor, namespace):
        for name, start in self.starts.items():
            namespace[f"v_{name}"] = runtime._unpack(visitor.values[name]) if name in visitor.values else start()

    def save(self, visitor, namespace):
        visitor.values = {name: runtime._pack(namespace[f"v_{name}"]) for name in self.starts}


def build(program, key):
    from .__main__ import start, translate, website

    compiler, code, problem = translate(Path(program).resolve())
    if problem:
        sys.exit(problem)
    if re.search(NEEDS_DISK, code):
        sys.exit("This website saves things on the server, so it needs a host that keeps files.")
    scratch = Path(tempfile.mkdtemp())
    namespace = start(compiler, code, runtime.Store(scratch / "none.kept.json"))
    site = website(compiler, namespace)
    site.visitors = CookieVisitors(key, namespace["_visitor"])
    # A picture is only served once a page has shown it, and this copy may be brand new.
    for name in site.pages:
        if name not in site.takes:
            site.show(name, site.visitors.find(None)[0])
    return site


def main(arguments):
    key = os.environ.get("HN_COOKIE_KEY", "")
    if not key:
        print("HN_COOKIE_KEY is not set, so a new one was made. Visitors' choices reset when the server does.")
        key = secrets.token_hex(32)
    return web.serve(build(arguments[0], key))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
