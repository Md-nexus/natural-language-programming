"""python3 playground/serve.py     builds the playground and serves it on this computer."""

import functools
import http.server
import json

from build import HERE, build


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        for header in json.loads((HERE / "vercel.json").read_text(encoding="utf-8"))["headers"][0]["headers"]:
            self.send_header(header["key"], header["value"])
        super().end_headers()


if __name__ == "__main__":
    handler = functools.partial(Handler, directory=str(build()))
    print("Playground at http://127.0.0.1:8765")
    http.server.ThreadingHTTPServer(("127.0.0.1", 8765), handler).serve_forever()
