"""Turns pages into a website served on this computer (docs/WEBSITES.md).

A page is a function. Visiting it runs it and collects what it shows. Clicking a
button runs it again with what was typed, and the clicked button's block runs.
"""

import datetime
import html
import math
import os
import re
import secrets
import socketserver
from http.cookies import CookieError, SimpleCookie
import sys
import threading
import time
import webbrowser
from contextlib import contextmanager
from email.parser import BytesParser
from email.policy import HTTP
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlsplit

from . import runtime

PICTURE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                 ".gif": "image/gif", ".webp": "image/webp", ".svg": "image/svg+xml"}
MEDIA_TYPES = {"video": {".mp4": "video/mp4", ".webm": "video/webm"},
               "audio": {".mp3": "audio/mpeg", ".wav": "audio/wav", ".ogg": "audio/ogg"}}

# name: page background, text, accent, card background
THEMES = {
    "plain": ("#ffffff", "#1a1a1a", "#0060a0", "#f4f6f8"),
    "forest": ("#f6f8f3", "#1f2a1f", "#2f6b3a", "#e8efe2"),
    "ocean": ("#f3f8fb", "#10222e", "#05688a", "#e1eff5"),
    "sunset": ("#fff8f3", "#2e1a14", "#b0451c", "#fdebdd"),
    "night": ("#121417", "#e8e8e8", "#7cc4ff", "#1e2228"),
}

STYLE = """
.columns { display: flex; flex-wrap: wrap; gap: 1rem; }
.columns > * { flex: 1 1 12rem; min-width: 0; }
.card { background: var(--card); padding: 1rem; border-radius: 10px; margin: 0.75rem 0; }
.top_menu { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; padding: 0.6rem 1rem; position: sticky; top: 0.5rem; z-index: 3; border: 1px solid color-mix(in srgb, var(--text) 18%, transparent); border-radius: 14px; background: color-mix(in srgb, var(--page) 85%, transparent); backdrop-filter: blur(10px); box-shadow: 0 6px 20px #0003; }
.top_menu p, .top_menu div { margin: 0; }
.top_menu > :first-child:not(:has(a), .burger), .top_menu > .burger + :not(:has(a)) { margin-inline-end: auto; }
.top_menu a { display: inline-flex; align-items: center; gap: 0.4rem; margin: 0; padding: 0.4rem 0.8rem; border-radius: 8px; text-decoration: none; color: var(--text); }
.top_menu a:hover { background: color-mix(in srgb, var(--accent) 25%, transparent); }
.top_menu .burger { display: none; }
@media (max-width: 40rem) {
  .top_menu:has(.burger) > div:has(a) { display: none; width: 100%; }
  .top_menu .burger:checked ~ div:has(a) { display: block; }
  .top_menu .burger { display: block; order: 1; margin: 0; appearance: none; width: 2.4rem; height: 2.4rem; border-radius: 8px; cursor: pointer; background: linear-gradient(var(--text) 0 0) 50% 30%, linear-gradient(var(--text) 0 0) 50% 50%, linear-gradient(var(--text) 0 0) 50% 70%; background-size: 1.3rem 2px; background-repeat: no-repeat; }
  .top_menu > div:has(a) { order: 2; }
}
footer.footer { margin-top: 3rem; padding-top: 1.5rem; border-top: 1px solid color-mix(in srgb, var(--text) 18%, transparent); }
.icon { width: 1.1em; height: 1.1em; flex: none; vertical-align: -0.15em; }
a.as_button { display: inline-flex; align-items: center; gap: 0.5rem; padding: 0.6rem 1.2rem; border-radius: 999px; background: var(--accent); color: var(--on-accent); text-decoration: none; }
a.as_button:hover, button:hover { filter: brightness(1.15); }
table { width: 100%; border-collapse: collapse; margin: 0.75rem 0; }
th, td { text-align: start; padding: 0.4rem 0.5rem; border-bottom: 1px solid var(--card); overflow-wrap: anywhere; }
body { background: var(--page); color: var(--text); font-family: system-ui, sans-serif; max-width: 48rem; margin: 0 auto; padding: 1.5rem; line-height: 1.5; }
img { max-width: 100%; height: auto; border-radius: 8px; }
p, a { overflow-wrap: anywhere; }
a { display: inline-block; margin: 0.25rem 0; color: var(--accent); }
label { display: block; margin: 0.75rem 0; }
textarea, input, select { display: block; width: 100%; box-sizing: border-box; padding: 0.5rem; font: inherit; }
fieldset { border: 0; padding: 0; margin: 0.75rem 0; }
.choice { margin: 0.25rem 0; }
video, audio, progress, iframe { width: 100%; }
iframe { aspect-ratio: 16 / 9; border: 0; }
blockquote { border-inline-start: 4px solid var(--accent); margin: 0.75rem 0; padding-inline-start: 1rem; }
pre { background: var(--card); padding: 0.75rem; overflow-x: auto; }
.choice input { display: inline; width: auto; }
.sentence > * { display: inline; margin: 0; }
.tabs { display: flex; flex-wrap: wrap; }
.tabs > input { position: absolute; opacity: 0; width: 1px; }
.tabs > label { margin: 0; padding: 0.4rem 0.8rem; cursor: pointer; border-bottom: 2px solid transparent; }
.tabs > input:checked + label { border-color: var(--accent); }
.tabs > input:focus-visible + label { outline: 2px solid var(--accent); }
.tabs > .panel { order: 1; width: 100%; display: none; }
.tabs > input:checked + label + .panel { display: block; }
[popover] { max-width: 90vw; border: 1px solid var(--accent); border-radius: 10px; background: var(--page); color: var(--text); }
svg { max-width: 100%; height: auto; }
button { padding: 0.5rem 1rem; font: inherit; border: 0; border-radius: 6px; background: var(--accent); color: var(--on-accent); cursor: pointer; }
@keyframes hn_fade { from { opacity: 0; } }
@keyframes hn_rise { from { opacity: 0; transform: translateY(1rem); } }
@keyframes hn_zoom { from { opacity: 0; transform: scale(0.95); } }
.swapped * { animation-name: none !important; }
@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
.message { padding: 0.5rem 1rem; border-left: 4px solid var(--accent); background: var(--card); border-radius: 8px; }
"""


class Redirect(BaseException):
    """Leaves the page after a click. Not a failure, so try never catches it."""

    def __init__(self, page=None, away=False):
        self.page, self.away = page, away


class Visit:
    """One run of one page."""

    def __init__(self, site, page, typed=None, clicked=None, argument=None):
        self.site, self.page, self.argument = site, page, argument
        self.typed, self.clicked = typed or {}, clicked
        self.parts = []
        self.messages = []
        self.boxes = 0
        self.buttons = 0
        self.in_button = False
        self.forms, self.popups, self.tab_sets, self.tab_group = [], 0, 0, []
        self.uploads = False
        self.share = None
        self.files = []       # your own css and js files for this page
        self.title = None
        self.description = None
        self.language = "en"
        self.icon = None
        self.direction = None
        self.hidden = False
        self.query = {}        # what follows ? in the address
        self.away = None       # another website to go to
        self.said, self.said_at = [], None


site_css = ""      # what the style blocks say
downloads = {}    # address -> file offered for download
site_files = []   # your own css and js files for every page
shared = {}       # address -> your own file, only ones the program uses
FILE_TYPES = {".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
              ".vtt": "text/vtt; charset=utf-8"}
FONT_TYPES = {".woff": "font/woff", ".woff2": "font/woff2", ".ttf": "font/ttf", ".otf": "font/otf"}
visit = None
folder = Path(".")
base = "http://127.0.0.1:8000"      # the website's own address, for links that come back to it
sections = {}      # section name -> the page it is on, when known
pictures = {}      # address -> file, only for pictures a page has shown
colours = THEMES["plain"]


def _visit(what):
    if visit is None:
        raise runtime.Failure(f'"{what}" only works on a page.')
    return visit


def _plain(value):
    """Sets and fixed groups are shown the way lists are."""
    return list(value) if isinstance(value, (tuple, runtime.Unique)) else value


def _escape(value):
    return html.escape(runtime.words(value), quote=True)


def styled(name, make):
    """style_name: marks what a page part has just added, so one style block can reach it."""
    current = _visit("style_name")
    before = len(current.parts)
    answer = make()
    if len(current.parts) == before:
        if current.in_button:      # what a click says is shown as a message, not where it was written
            return answer
        raise runtime.Failure(f'style_name "{name}" is on something that shows nothing.')
    part = current.parts[before]
    for tag in ("button", "img", "select", "textarea", "input", "a", r"[a-z][a-z0-9]*"):
        found = re.search(rf"<{tag}(?=[\s>])[^>]*>", part)
        if found:
            break
    opening = found.group(0)
    if ' class="' in opening:
        marked = opening.replace(' class="', f' class="sn-{name} ', 1)
    else:
        marked = re.sub(r"^<([a-z][a-z0-9]*)", rf'<\1 class="sn-{name}"', opening)
    current.parts[before] = part[:found.start()] + marked + part[found.end():]
    return answer


def _say(value):
    """show, while a page is running."""
    if isinstance(value, dict):
        lines = [f"{runtime.words(k)}: {runtime.words(v)}" for k, v in value.items()]
    else:
        lines = [runtime.words(value)]
    if visit.in_button:
        visit.messages.extend(lines)
    else:
        visit.parts.extend("<p>%s</p>" % html.escape(line).replace("\n", "<br>") for line in lines)


def theme(name):
    """Sets the colours of the whole website."""
    global colours
    chosen = runtime.words(name)
    if chosen not in THEMES:
        raise runtime.Failure(f'There is no theme called "{chosen}". Choose from: {", ".join(THEMES)}.')
    colours = THEMES[chosen]


@contextmanager
def box(kind):
    """columns, card, top_menu and the other areas."""
    current = _visit(kind)
    if kind == "form_area":
        name = f"form{len(current.forms) + 1}"
        current.forms.append(name)
        start = len(current.parts)
        try:
            yield
        finally:
            current.parts[start:] = [re.sub(r"<(input|select|textarea|button)\b", rf'<\1 form="{name}"', part)
                                     for part in current.parts[start:]]
        return
    if kind == "tabs":
        current.tab_sets += 1
        current.tab_group.append([current.tab_sets, 0])
    tag = {"top_menu": "nav", "header": "header", "footer": "footer", "sidebar": "aside",
           "article_area": "article", "main_area": "main", "search_area": "search", "address_area": "address"}.get(kind, "div")
    current.parts.append(f'<{tag} class="{kind}">')
    try:
        start = len(current.parts)
        yield
    finally:
        if kind == "top_menu" and any("<a " in part for part in current.parts[start:]):
            # On narrow screens the links fold away behind this button.
            current.parts.insert(start, '<input type="checkbox" class="burger" aria-label="Menu">')
        current.parts.append(f"</{tag}>")
        if kind == "tabs":
            current.tab_group.pop()


@contextmanager
def tab(label):
    current = _visit("tab")
    if not current.tab_group:
        raise runtime.Failure('"tab" goes inside tabs { }.')
    group = current.tab_group[-1]
    name, value = f"tabs{group[0]}", str(group[1])
    group[1] += 1
    checked = " checked" if current.typed.get(name, "0") == value else ""
    current.parts.append(f'<input type="radio" id="{name}_{value}" name="{name}" value="{value}"{checked}>'
                         f'<label for="{name}_{value}">{_escape(label)}</label><div class="panel">')
    try:
        yield
    finally:
        current.parts.append("</div>")


@contextmanager
def popup(label):
    current = _visit("popup")
    current.popups += 1
    name = f"popup{current.popups}"
    current.parts.append(f'<p><button type="button" popovertarget="{name}">{_escape(label)}</button></p>'
                         f'<div popover id="{name}">')
    try:
        yield
    finally:
        current.parts.append(f'<p><button type="button" popovertarget="{name}">Close</button></p></div>')


@contextmanager
def drawing(width, height):
    current = _visit("drawing")
    width, height = runtime._whole(width, "drawing"), runtime._whole(height, "drawing")
    current.parts.append(f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">')
    try:
        yield
    finally:
        current.parts.append("</svg>")


def _shape(what, tag, colour, inside=None, **sizes):
    attributes = " ".join(f'{k}="{runtime._whole(v, what)}"' for k, v in sizes.items())
    paint = "var(--accent)" if colour is None else _escape(colour)
    paint = f'stroke="{paint}" stroke-width="2"' if tag == "line" else f'fill="{paint}"'
    end = "/>" if inside is None else f">{_escape(inside)}</{tag}>"
    _part(what, f"<{tag} {attributes} {paint}{end}")


def draw_circle(x, y, radius, colour=None):
    _shape("draw_circle", "circle", colour, cx=x, cy=y, r=radius)


def draw_rectangle(x, y, width, height, colour=None):
    _shape("draw_rectangle", "rect", colour, x=x, y=y, width=width, height=height)


def draw_line(x, y, to_x, to_y, colour=None):
    _shape("draw_line", "line", colour, x1=x, y1=y, x2=to_x, y2=to_y)


def draw_text(text, x, y, colour=None):
    _shape("draw_text", "text", colour, inside=text, x=x, y=y)


class Wide:
    def __init__(self, text, columns, rows):
        self.text, self.columns, self.rows = text, columns, rows


def wide_cell(text, across=1, down=1):
    return Wide(text, runtime._whole(across, "wide_cell"), runtime._whole(down, "wide_cell"))


def italic_text(text):
    _part("italic_text", f"<p><em>{_escape(text)}</em></p>")


def highlighted_text(text):
    _part("highlighted_text", f"<p><mark>{_escape(text)}</mark></p>")


def line_break():
    _part("line_break", "<br>")


def definition_list(items):
    if not isinstance(items, dict):
        raise runtime.Failure(f"definition_list needs a map, not {runtime.kind(items)}.")
    rows = "".join(f"<dt><strong>{_escape(k)}</strong></dt><dd>{_escape(v)}</dd>" for k, v in items.items())
    _part("definition_list", f"<dl>{rows}</dl>")


def meter(value, out_of):
    value, out_of = runtime._whole(value, "meter"), runtime._whole(out_of, "meter")
    _part("meter", f'<meter value="{value}" max="{out_of}">{value} of {out_of}</meter>')


def download_link(text, file):
    _visit("download_link")
    name = runtime.words(file)
    path = (folder / name).resolve()
    if (folder not in path.parents or not path.is_file() or path.suffix.lower() not in UPLOAD_TYPES
            or path.name.endswith((".kept.json", ".visitors.json", ".accounts.json"))):
        raise runtime.Failure(f'I can\'t offer "{name}" for download.')
    address = "/downloads/" + quote(path.relative_to(folder).as_posix())
    downloads[address] = path
    _part("download_link", f'<div><a href="{html.escape(address)}" download>{_escape(text)}</a></div>')


def check_list(label, choices):
    current, name, _ = _field("check_list")
    picked, items = [], ""
    for i, option in enumerate(_options(choices, "check_list")):
        on = f"{name}_{i}" in current.typed
        if on:
            picked.append(option)
        items += (f'<label class="choice"><input type="checkbox" name="{name}_{i}"'
                  f'{" checked" if on else ""}> {_escape(option)}</label>')
    current.parts.append(f"<fieldset><legend>{_escape(label)}</legend>{items}</fieldset>")
    return picked


def web_address_box(label, optional=False, start=None, off=False, locked=False):
    current, value = _typed_box("web_address_box", "url", label, optional, start, off, locked)
    if value and not (off or locked) and not value.startswith(("http://", "https://")):
        _refuse(current, "web address", label)
    return value


def phone_box(label, optional=False, start=None, off=False, locked=False):
    return _typed_box("phone_box", "tel", label, optional, start, off, locked)[1]


def search_box(label, optional=False, start=None, off=False, locked=False):
    return _typed_box("search_box", "search", label, optional, start, off, locked)[1]


def month_box(label, optional=False, start=None, off=False, locked=False):
    return _typed_box("month_box", "month", label, optional, start, off, locked)[1]


def week_box(label, optional=False, start=None, off=False, locked=False):
    return _typed_box("week_box", "week", label, optional, start, off, locked)[1]


def page_picture(file, website):
    address = _picture_address(file, "page_picture")
    website = runtime.words(website)
    if not website.startswith(("http://", "https://")):
        raise runtime.Failure("page_picture needs your website's address, starting with https://.")
    _visit("page_picture").share = website.rstrip("/") + address


UPLOAD_TYPES = {".txt", ".csv", ".json", ".md", ".log", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf", ".mp3", ".mp4"}


UPLOADS_LIMIT = 100_000_000      # most bytes kept in uploads/ altogether


def _upload(current, label, sent):
    """Saves one file a visitor sent and gives its name."""
    original = Path(sent[0].replace("\\", "/")).name
    suffix = Path(original).suffix.lower()
    if suffix not in UPLOAD_TYPES:
        _refuse(current, "kind of file", label)
    place = folder / "uploads"
    place.mkdir(exist_ok=True)
    if sum(f.stat().st_size for f in place.iterdir() if f.is_file()) + len(sent[1]) > UPLOADS_LIMIT:
        current.messages.append("This website can't take any more files.")
        raise Redirect()
    stem = re.sub(r"[^\w-]+", "_", Path(original).stem)[:40] or "file"
    saved = f"uploads/{stem}_{secrets.token_hex(4)}{suffix}"
    (folder / saved).write_bytes(sent[1])
    return saved


def file_box(label, optional=False):
    current, name, typed = _field("file_box")
    current.uploads = True
    current.parts.append(f'<label>{_escape(label)}<input type="file" name="{name}"{_required(optional)}></label>')
    if not isinstance(typed, tuple) or not typed[0]:
        return None
    return _upload(current, label, typed)


def files_box(label, optional=False):
    current, name, typed = _field("files_box")
    current.uploads = True
    current.parts.append(f'<label>{_escape(label)}<input type="file" name="{name}" multiple{_required(optional)}></label>')
    sent = typed if isinstance(typed, list) else [typed]
    return [_upload(current, label, one) for one in sent if isinstance(one, tuple) and one[0]]


def page_address(page, value):
    return f"/{quote(page)}/{quote(runtime.words(value), safe='')}"


def bullet_list(items):
    current = _visit("bullet_list")
    items = _plain(items)
    if not isinstance(items, (list, dict)):
        raise runtime.Failure(f"bullet_list needs a list or a map, not {runtime.kind(items)}.")
    if isinstance(items, dict):
        items = [f"{runtime.words(k)}: {runtime.words(v)}" for k, v in items.items()]
    current.parts.append(_list_markup("ul", items))


def _list_markup(tag, items):
    """A list inside a list goes under the item before it."""
    rows = []
    for item in items:
        if isinstance(item, list) and rows:
            rows[-1] += _list_markup(tag, item)
        else:
            rows.append(_escape(item))
    return f"<{tag}>" + "".join(f"<li>{row}</li>" for row in rows) + f"</{tag}>"


def table(rows, headings=None, caption=None, totals=None, row_headings=False):
    current = _visit("table")
    rows = _plain(rows)
    if isinstance(rows, dict):
        rows = [[key, value] for key, value in rows.items()]
    if not isinstance(rows, list) or (headings is not None and not isinstance(headings, list)):
        raise runtime.Failure("table needs a map, or a list of rows, and its headings need to be a list.")

    def line(cells, tag, first=None):
        cells = cells if isinstance(cells, list) else [cells]
        out = ""
        for index, cell in enumerate(cells):
            name = first if index == 0 and first else tag
            extra = ' scope="row"' if name == "th" and tag == "td" else ""
            if isinstance(cell, Wide):
                extra += f' colspan="{cell.columns}" rowspan="{cell.rows}"'
                cell = cell.text
            out += f"<{name}{extra}>{_escape(cell)}</{name}>"
        return f"<tr>{out}</tr>"

    first = "th" if row_headings else None
    head = "" if headings is None else f"<thead>{line(headings, 'th')}</thead>"
    if caption is not None:
        head = f"<caption>{_escape(caption)}</caption>{head}"
    foot = "" if totals is None else f"<tfoot>{line(totals, 'td', first)}</tfoot>"
    body = "".join(line(r, "td", first) for r in rows)
    current.parts.append(f"<table>{head}<tbody>{body}</tbody>{foot}</table>")


def use_file(name):
    """Your own HTML goes where this is written; CSS and JavaScript apply to the page or the site."""
    path = (folder / name).resolve()
    if folder not in path.parents or not path.is_file():
        raise runtime.Failure(f'I can\'t find "{name}" next to your program.')
    if path.suffix.lower() == ".html":
        _visit("use_file").parts.append(path.read_text(encoding="utf-8-sig"))
        return
    address = "/files/" + quote(path.relative_to(folder).as_posix())
    shared[address] = path
    files = site_files if visit is None else visit.files
    if address not in files:
        files.append(address)


def heading(text):
    _visit("heading").parts.append(f"<h1>{_escape(text)}</h1>")


def _picture_address(file, what):
    """Checks a picture kept next to the program and lets the browser fetch it."""
    _visit(what)
    name = runtime.words(file)
    path = (folder / name).resolve()
    if path.suffix.lower() not in PICTURE_TYPES:
        raise runtime.Failure(f'"{name}" is not a picture I can show. Use a png, jpg, gif, webp or svg file.')
    if folder not in path.parents or not path.is_file():
        raise runtime.Failure(f'I can\'t find the picture "{name}" next to your program.')
    address = "/pictures/" + quote(path.relative_to(folder).as_posix())
    pictures[address] = path
    return address


def picture(file, description, to=None, caption=None, small=None):
    current = _visit("picture")
    image = f'<img src="{html.escape(_picture_address(file, "picture"))}" alt="{_escape(description)}">'
    if small is not None:
        image = (f'<picture><source media="(max-width: 600px)" '
                 f'srcset="{html.escape(_picture_address(small, "picture"))}">{image}</picture>')
    if to is not None:
        image = f'<a href="{_address(current, to)}">{image}</a>'
    if caption is not None:
        image = f"<figure>{image}<figcaption>{_escape(caption)}</figcaption></figure>"
    current.parts.append(image)


ICONS = {   # line drawings on a 24 by 24 grid
    "home": "M3 11l9-8 9 8M5 10v10h14V10M10 20v-6h4v6",
    "car": "M3 16v-4l3-6h12l3 6v4zM6 16v3M18 16v3M3 12h18",
    "palette": "M12 3a9 9 0 1 0 0 18c2 0 1-3 3-3h3c2 0 3-1 3-4a9 9 0 0 0-9-11zM7.5 11h.01M10 7.5h.01M15 7.5h.01",
    "pin": "M12 21s7-6 7-12a7 7 0 0 0-14 0c0 6 7 12 7 12zM12 11a2 2 0 1 0 0-4 2 2 0 0 0 0 4z",
    "arrow": "M4 12h16M14 6l6 6-6 6",
}


def _icon(name):
    if name not in ICONS:
        raise runtime.Failure(f'There is no icon called "{name}". Choose from: {", ".join(ICONS)}.')
    return (f'<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="{ICONS[name]}"/></svg>')


def link(text, to, new_tab=False, icon=None, as_button=False):
    current = _visit("link")
    tab_words = ' target="_blank" rel="noopener"' if new_tab else ""
    looks = ' class="as_button"' if runtime.truth(as_button) else ""
    drawn = "" if icon is None else _icon(runtime.words(icon))
    current.parts.append(f'<div><a href="{_address(current, to)}"{looks}{tab_words}>{drawn}{_escape(text)}</a></div>')


def _address(current, to):
    """Where a link goes: another website, a page or a section."""
    if to.startswith("/") or ":" in to:
        address = html.escape(to)
    elif to in current.site.pages:
        address = "/" if to == "home" else f"/{quote(to)}"
    else:
        page = sections.get(to)
        here = page in (None, current.page)
        address = f"#{quote(to)}" if here else ("/" if page == "home" else f"/{quote(page)}") + f"#{quote(to)}"
    return address


@contextmanager
def section(name):
    current = _visit("section")
    current.parts.append(f'<section id="{html.escape(name)}">')
    try:
        yield
    finally:
        current.parts.append("</section>")


def _field(what):
    """The next box on the page, and what was sent for it."""
    current = _visit(what)
    name = f"box{current.boxes}"
    current.boxes += 1
    return current, name, current.typed.get(name)


def _options(choices, what):
    choices = _plain(choices)
    if not isinstance(choices, (list, dict)) or not choices:
        raise runtime.Failure(f"{what} needs a list or a map with something in it.")
    return list(choices)


def _picked(typed, options, start=None):
    if typed and typed.isdecimal() and int(typed) < len(options):
        return int(typed)
    for index, option in enumerate(options):
        if start is not None and runtime.is_(option, start):
            return index
    return 0


def drop_down(label, choices, start=None, off=False):
    current, name, typed = _field("drop_down")
    groups = None
    if isinstance(choices, dict) and choices and all(isinstance(v, list) for v in choices.values()):
        groups, options = choices, [item for v in choices.values() for item in v]
        if not options:
            raise runtime.Failure("drop_down needs a list or a map with something in it.")
    else:
        options = _options(choices, "drop_down")
    chosen = _picked(None if off else typed, options, start)

    def choice(i):
        return f'<option value="{i}"{" selected" if i == chosen else ""}>{_escape(options[i])}</option>'

    if groups is None:
        items = "".join(choice(i) for i in range(len(options)))
    else:
        items, number = "", 0
        for heading_text, values in groups.items():
            inside = "".join(choice(i) for i in range(number, number + len(values)))
            items += f'<optgroup label="{_escape(heading_text)}">{inside}</optgroup>'
            number += len(values)
    switched = " disabled" if off else ""
    current.parts.append(f'<label>{_escape(label)}<select name="{name}"{switched}>{items}</select></label>')
    return options[chosen]


def radio_buttons(label, choices, start=None, off=False):
    current, name, typed = _field("radio_buttons")
    options = _options(choices, "radio_buttons")
    chosen = _picked(None if off else typed, options, start)
    switched = " disabled" if off else ""
    items = "".join(f'<label class="choice"><input type="radio" name="{name}" value="{i}"'
                    f'{" checked" if i == chosen else ""}{switched}> {_escape(o)}</label>' for i, o in enumerate(options))
    current.parts.append(f"<fieldset><legend>{_escape(label)}</legend>{items}</fieldset>")
    return options[chosen]


def checkbox(label, start=False, off=False):
    current, name, typed = _field("checkbox")
    on = runtime.truth(start) if off or not current.typed else typed is not None
    marks = (" checked" if on else "") + (" disabled" if off else "")
    current.parts.append(f'<label class="choice"><input type="checkbox" name="{name}"{marks}> {_escape(label)}</label>')
    return on


def number_box(label, at_least=None, at_most=None, optional=False, start=None, off=False, locked=False):
    current, name, typed = _field("number_box")
    limits = "".join(f' {word}="{_escape(value)}"' for word, value in (("min", at_least), ("max", at_most))
                     if value is not None)
    first = "" if start is None else runtime.words(start)
    fixed = off or locked
    marks = (f' value="{html.escape(first)}"' if first else "") + (" disabled" if off else "") + (" readonly" if locked else "")
    current.parts.append(f'<label>{_escape(label)}<input type="number" step="any" name="{name}"'
                         f'{limits}{marks}{"" if fixed else _required(optional)}></label>')
    if fixed or typed is None:
        return 0 if start is None else start
    if typed == "" and optional:
        return 0
    try:
        number = float(typed)
    except ValueError:
        number = None
    if (number is None or not math.isfinite(number) or (at_least is not None and number < at_least)
            or (at_most is not None and number > at_most)):
        _refuse(current, "number", label)
    return int(number) if number.is_integer() else number


def _required(optional):
    return "" if optional else " required"


def _refuse(current, what, label):
    current.messages.append(f'Please check the {what} in "{runtime.words(label)}".')
    raise Redirect()


def _typed_box(what, kind, label, optional, start=None, off=False, locked=False, at_most=None):
    current, name, typed = _field(what)
    first = "" if start is None else start.isoformat() if isinstance(start, datetime.date) else runtime.words(start)
    fixed = off or locked
    value = first if fixed or typed is None else typed
    marks = f' value="{html.escape(first)}"' if first else ""
    marks += (" disabled" if off else "") + (" readonly" if locked else "")
    if at_most is not None:
        at_most = runtime._whole(at_most, what)
        marks += f' maxlength="{at_most}"'
        if not fixed and len(value) > at_most:
            _refuse(current, "length of the text", label)
    current.parts.append(f'<label>{_escape(label)}<input type="{kind}" name="{name}"{marks}'
                         f'{"" if fixed else _required(optional)}></label>')
    return current, value


def text_box(label, optional=False, suggestions=None, start=None, off=False, locked=False, at_most=None):
    current, value = _typed_box("text_box", "text", label, optional, start, off, locked, at_most)
    if suggestions is not None:
        name = f"suggest{current.boxes}"
        options = "".join(f'<option value="{_escape(s)}">' for s in _options(suggestions, "text_box"))
        current.parts[-1] = current.parts[-1].replace("<input ", f'<input list="{name}" ')
        current.parts.append(f'<datalist id="{name}">{options}</datalist>')
    return value


def email_box(label, optional=False, start=None, off=False, locked=False):
    current, value = _typed_box("email_box", "email", label, optional, start, off, locked)
    if value and not (off or locked) and ("@" not in value or " " in value):
        _refuse(current, "email address", label)
    return value


def password_box(label, optional=False):
    return _typed_box("password_box", "password", label, optional)[1]


def time_box(label, optional=False, start=None, off=False, locked=False):
    return _typed_box("time_box", "time", label, optional, start, off, locked)[1]


def colour_box(label):
    current, name, typed = _field("colour_box")
    value = typed if typed and re.fullmatch(r"#[0-9a-fA-F]{6}", typed) else "#000000"
    current.parts.append(f'<label>{_escape(label)}<input type="color" name="{name}" value="{value}"></label>')
    return value


def date_box(label, optional=False, start=None, off=False, locked=False):
    current, value = _typed_box("date_box", "date", label, optional, start, off, locked)
    if not value:
        return None
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        _refuse(current, "date", label)


def long_text_box(label, optional=False, start=None, off=False, locked=False, at_most=None):
    current, name, typed = _field("long_text_box")
    first = "" if start is None else runtime.words(start)
    fixed = off or locked
    marks = (" disabled" if off else "") + (" readonly" if locked else "")
    if at_most is not None:
        at_most = runtime._whole(at_most, "long_text_box")
        marks += f' maxlength="{at_most}"'
    value = first if fixed or typed is None else typed.replace("\r\n", "\n")
    if at_most is not None and not fixed and len(value) > at_most:
        _refuse(current, "length of the text", label)
    current.parts.append(f'<label>{_escape(label)}<textarea name="{name}" rows="5"{marks}'
                         f'{"" if fixed else _required(optional)}>\n{html.escape(first)}</textarea></label>')
    return value


def hidden_box(value):
    current, name, typed = _field("hidden_box")
    current.parts.append(f'<input type="hidden" name="{name}" value="{_escape(value)}">')
    return runtime.words(value) if typed is None else typed


def reset_button(label):
    _part("reset_button", f'<p><button type="reset">{_escape(label)}</button></p>')


def off_button(label):
    _part("off_button", f'<p><button type="button" disabled>{_escape(label)}</button></p>')


def _marked(what, tag, text):
    _part(what, f"<p><{tag}>{_escape(text)}</{tag}></p>")


def superscript_text(text):
    _marked("superscript_text", "sup", text)


def subscript_text(text):
    _marked("subscript_text", "sub", text)


def deleted_text(text):
    _marked("deleted_text", "del", text)


def inserted_text(text):
    _marked("inserted_text", "ins", text)


def underlined_text(text):
    _marked("underlined_text", "u", text)


def keyboard_text(text):
    _marked("keyboard_text", "kbd", text)


def abbreviation(short, meaning):
    _part("abbreviation", f'<p><abbr title="{_escape(meaning)}">{_escape(short)}</abbr></p>')


def time_text(value):
    if not isinstance(value, datetime.date):
        raise runtime.Failure(f"time_text needs a date or a time, not {runtime.kind(value)}.")
    _part("time_text", f'<p><time datetime="{value.isoformat()}">{_escape(value)}</time></p>')


def page_direction(direction):
    chosen = {"right_to_left": "rtl", "left_to_right": "ltr"}.get(runtime.words(direction))
    if chosen is None:
        raise runtime.Failure('page_direction is "right_to_left" or "left_to_right".')
    _visit("page_direction").direction = chosen


def hide_from_search():
    _visit("hide_from_search").hidden = True


def slider(label, start, end):
    current, name, typed = _field("slider")
    start, end = runtime._whole(start, "slider"), runtime._whole(end, "slider")
    try:
        value = min(max(int(typed), start), end)
    except (TypeError, ValueError):
        value = start
    current.parts.append(f'<label>{_escape(label)}<input type="range" name="{name}" min="{start}" '
                         f'max="{end}" value="{value}"></label>')
    return value


def _part(what, markup):
    _visit(what).parts.append(markup)


def subheading(text):
    _part("subheading", f"<h2>{_escape(text)}</h2>")


def small_heading(text):
    _part("small_heading", f"<h3>{_escape(text)}</h3>")


def strong_text(text):
    _part("strong_text", f"<p><strong>{_escape(text)}</strong></p>")


def small_text(text):
    _part("small_text", f"<p><small>{_escape(text)}</small></p>")


def quote_text(text, by=None):
    source = "" if by is None else f"<footer>{_escape(by)}</footer>"
    _part("quote", f"<blockquote><p>{_escape(text)}</p>{source}</blockquote>")


def code_block(text):
    _part("code_block", f"<pre><code>{_escape(text)}</code></pre>")


def divider():
    _part("divider", "<hr>")


def numbered_list(items):
    items = _plain(items)
    if not isinstance(items, list):
        raise runtime.Failure(f"numbered_list needs a list, not {runtime.kind(items)}.")
    _part("numbered_list", _list_markup("ol", items))


def progress_bar(value, out_of):
    runtime._ordered(value, out_of)
    _part("progress_bar", f'<progress value="{_escape(value)}" max="{_escape(out_of)}"></progress>')


def _shared_address(file, kinds, what):
    name = runtime.words(file)
    path = (folder / name).resolve()
    if path.suffix.lower() not in kinds:
        raise runtime.Failure(f'{what} can use {", ".join(kinds)} files.')
    if folder not in path.parents or not path.is_file():
        raise runtime.Failure(f'I can\'t find "{name}" next to your program.')
    address = "/files/" + quote(path.relative_to(folder).as_posix())
    shared[address] = path
    return address


def _media(tag, file, description, marks="", inside=""):
    current = _visit(tag)
    address = _shared_address(file, MEDIA_TYPES[tag], tag)
    current.parts.append(f'<{tag} controls src="{html.escape(address)}" aria-label="{_escape(description)}"{marks}>'
                         f"{inside}</{tag}>")


def video(file, description, loop=False, autoplay=False, muted=False, subtitles=None, cover=None):
    # Browsers only start a video by itself when it has no sound.
    marks = (" loop" if loop else "") + (" autoplay playsinline" if autoplay else "") + (" muted" if muted or autoplay else "")
    if cover is not None:
        marks += f' poster="{html.escape(_picture_address(cover, "video"))}"'
    inside = ""
    if subtitles is not None:
        address = _shared_address(subtitles, {".vtt": None}, "subtitles")
        inside = f'<track kind="captions" src="{html.escape(address)}" label="Subtitles" default>'
    _media("video", file, description, marks, inside)


def audio(file, description, loop=False, autoplay=False):
    _media("audio", file, description, (" loop" if loop else "") + (" autoplay" if autoplay else ""))


def embed(address, title):
    address = runtime.words(address)
    if not address.startswith("https://"):
        raise runtime.Failure("embed needs an address that starts with https://.")
    _part("embed", f'<iframe src="{html.escape(address)}" title="{_escape(title)}" loading="lazy" '
                   'sandbox="allow-scripts allow-same-origin allow-popups" allowfullscreen></iframe>')


def page_title(text):
    _visit("page_title").title = runtime.words(text)


def page_description(text):
    _visit("page_description").description = runtime.words(text)


def page_language(code):
    code = runtime.words(code)
    if not re.fullmatch(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*", code):
        raise runtime.Failure(f'"{code}" is not a language code. Use one such as "en", "fr" or "pt-BR".')
    _visit("page_language").language = code


def page_icon(file):
    _visit("page_icon").icon = _picture_address(file, "page_icon")


@contextmanager
def fold_out(label):
    current = _visit("fold_out")
    current.parts.append(f"<details><summary>{_escape(label)}</summary>")
    try:
        yield
    finally:
        current.parts.append("</details>")


def button(label):
    """Adds the button, and says whether it is the one that was clicked."""
    current = _visit("button")
    number = str(current.buttons)
    current.buttons += 1
    current.parts.append(f'<p><button name="button" value="{number}">{_escape(label)}</button></p>')
    _answer(current, number)
    if current.clicked != number:
        return False
    current.in_button = True
    return True


def _answer(current, number):
    """Puts what the last click said right under the thing that was clicked."""
    if current.said_at == (current.page, number):
        current.parts += [f'<p class="message" role="status">{html.escape(m)}</p>' for m in current.said]
        current.said = []


def colour_grid(colours, chosen=None):
    """Little colour squares. Gives the name of the one just clicked, or nothing."""
    current = _visit("colour_grid")
    if not isinstance(colours, dict):
        raise runtime.Failure("colour_grid needs a map from colour names to colours.")
    picked, squares = None, []
    for name, colour in colours.items():
        if not re.fullmatch(r"#[0-9a-fA-F]{3,8}|[a-zA-Z]+", str(colour)):
            raise runtime.Failure(f'"{colour}" is not a colour.')
        number = str(current.buttons)
        current.buttons += 1
        on = "true" if name == chosen else "false"
        squares.append(f'<button class="swatch" name="button" value="{number}" title="{_escape(name)}" '
                       f'aria-label="{_escape(name)}" aria-pressed="{on}" style="background:{colour}"></button>')
        if current.clicked == number:
            picked = name
    current.parts.append(f'<div class="swatches">{"".join(squares)}</div>')
    return picked


def done():
    raise Redirect()


def go_to(page):
    if not _visit("go_to").in_button:
        raise runtime.Failure('"go_to" only works inside a button.')
    raise Redirect(page)


def go_to_website(address):
    """Sends the visitor to another website, such as a payment provider's checkout."""
    if not _visit("go_to_website").in_button:
        raise runtime.Failure('"go_to_website" only works inside a button.')
    address = runtime.words(address)
    if not address.startswith("https://") or any(c <= " " or c > "~" for c in address):
        raise runtime.Failure("go_to_website needs a whole address that starts with https://.")
    raise Redirect(address, away=True)


def address_value(name):
    """The value of ?name=... in the page's address, or nothing. Visitors can type anything there."""
    return _visit("address_value").query.get(runtime.words(name))


# Asks the server once a second whether the code has changed.
RELOAD = ('<script>(()=>{const v="%s";setInterval(async()=>{try{const r=await fetch("/__version",{cache:"no-store"});'
          'if(r.ok&&await r.text()!==v)location.reload()}catch(e){}},1000)})()</script>')


SMOOTH = """<script>(()=>{let busy=false;
addEventListener("submit",async e=>{const form=e.target;if(form.method!=="post"||form.hasAttribute("action"))return;e.preventDefault();if(busy)return;busy=true;
const data=new FormData(form);const by=e.submitter;if(by&&by.name)data.append(by.name,by.value);
const body=form.enctype==="multipart/form-data"?data:new URLSearchParams(data);
try{const reply=await fetch(location.href,{method:"POST",body,headers:{"X-HN":"1"}});
const go=reply.headers.get("X-HN-Go");if(go){location.href=go;return}const next=new DOMParser().parseFromString(await reply.text(),"text/html");
const to=new URL(reply.url);const moved=to.pathname+to.search!==location.pathname+location.search;document.documentElement.classList.add("swapped");
document.title=next.title;document.querySelector("style").textContent=next.querySelector("style").textContent;
document.body.innerHTML=next.body.innerHTML;if(moved){history.pushState(null,"",reply.url);scrollTo(0,0)}}
catch(error){location.reload()}finally{busy=false}});
addEventListener("popstate",()=>location.reload())})()</script>"""


def remember():
    """What the running program has set up, so a broken save can be undone."""
    return site_css, colours, list(site_files), sections, dict(pictures), dict(downloads), dict(shared)


def forget():
    global site_css, colours, sections
    site_css, colours, sections = "", THEMES["plain"], {}
    for kept in (site_files, pictures, downloads, shared):
        kept.clear()


def restore(state):
    global site_css, colours, sections
    site_css, colours, files, sections = state[:4]
    site_files[:] = files
    for kept, old in zip((pictures, downloads, shared), state[4:]):
        kept.clear()
        kept.update(old)


class Site:
    broken = False      # the latest save has a mistake in it
    live = None         # changes whenever the code does, so open pages reload
    static = False      # being written out as plain files

    def replace(self, new):
        for name in ("pages", "takes", "namespace", "explain", "title", "visitors"):
            setattr(self, name, getattr(new, name))

    def mistake(self):
        return self.document("<h1>There is a mistake in the code</h1>"
                             "<p>The details are in the terminal. This page updates when you save a fix.</p>")

    def __init__(self, names, namespace, explain, title, visitors):
        self.pages = list(names)
        self.takes = {n for n, page in names.items() if page.inputs} if isinstance(names, dict) else set()
        self.namespace, self.explain, self.title = namespace, explain, title
        self.visitors = visitors
        self.lock = threading.Lock()

    def run(self, current, visitor):
        global visit
        visit = current
        current.visitor = visitor
        runtime.screen = _say
        try:
            self.visitors.load(visitor, self.namespace)
            try:
                self.namespace[f"p_{current.page}"](*([current.argument] if current.page in self.takes else []))
            except runtime.End:
                pass
            except Redirect:
                self.visitors.save(visitor, self.namespace)
                raise
            self.visitors.save(visitor, self.namespace)
        finally:
            visit = None
            runtime.screen = None

    def failed(self, error):
        if self.static:
            raise error
        report = self.explain(error)
        print(report, flush=True)
        # The full report has file names and code, so it goes to the terminal, not the visitor.
        return self.document("<h1>Something went wrong</h1><p>The details are in the terminal.</p>")

    def document(self, body, files=(), title=None, description=None, language="en", icon=None, share=None, direction=None, hidden=False):
        files = list(dict.fromkeys([*site_files, *files]))
        styles = "".join(f'<link rel="stylesheet" href="{html.escape(a)}">' for a in files if a.endswith(".css"))
        scripts = "".join(f'<script src="{html.escape(a)}"></script>' for a in files if a.endswith(".js"))
        from . import shapes
        way = f' dir="{direction}"' if direction else ""
        own_scripts = scripts or "<script" in body      # yours, from use_file
        smooth = "" if own_scripts or self.static else SMOOTH
        drawing = shapes.SCRIPT if 'class="hn3d' in body or 'class="swatches"' in body else ""
        reload = RELOAD % self.live if self.live else ""
        return (f'<!doctype html><html lang="{language}"{way}><head><meta charset="utf-8">'
                + ('<meta name="robots" content="noindex">' if hidden else "") +
                '<meta name="viewport" content="width=device-width, initial-scale=1">'
                f"<title>{html.escape(title or self.title)}</title>"
                + (f'<meta name="description" content="{html.escape(description)}">' if description else "")
                + (f'<meta property="og:image" content="{html.escape(share)}">' if share else "")
                + f'<link rel="icon" href="{html.escape(icon) if icon else "data:,"}">' +
                "<style>:root { --page: %s; --text: %s; --accent: %s; --card: %s; --on-accent: %s; }%s%s</style>" % (*colours, "#121417" if colours == THEMES["night"] else "#fff", STYLE, site_css)
                + f"{styles}</head><body>{body}{scripts}{smooth}{drawing}{reload}</body></html>")

    def show(self, page, visitor, argument=None, query=None):
        with self.lock:
            if self.broken or page not in self.pages:
                return self.mistake()
            current = Visit(self, page, argument=argument)
            current.query = query or {}
            current.said, visitor.messages = visitor.messages, []
            current.said_at, visitor.said_at = visitor.said_at, None
            try:
                self.run(current, visitor)
            except Redirect:
                pass
            except Exception as error:
                return self.failed(error)
            if self.static:
                return self.document("".join(current.parts), current.files, current.title, current.description,
                                     current.language, current.icon, current.share, current.direction, current.hidden)
            said = "".join(f'<p class="message">{html.escape(m)}</p>' for m in current.said)
            proof = (f'<input type="hidden" name="token" value="{visitor.token}">'
                     f'<input type="hidden" name="version" value="{visitor.version}">')
            sending = ' enctype="multipart/form-data"' if current.uploads else ""
            others = "".join(f'<form id="{name}" method="post"{sending}>'
                             f'{proof.replace("<input", f"<input form={chr(34)}{name}{chr(34)}")}</form>'
                             for name in current.forms)
            return self.document(
                f'{said}<form method="post"{sending}>{proof}{"".join(current.parts)}</form>{others}',
                current.files, current.title, current.description, current.language, current.icon, current.share,
                current.direction, current.hidden)

    def click(self, page, typed, visitor, argument=None, query=None):
        """Returns (page to show next, None) or (None, an error document)."""
        with self.lock:
            if self.broken or page not in self.pages:
                return None, self.mistake()
            if typed.get("version") != str(visitor.version):
                visitor.messages = ["The page had changed, so nothing was done. Please try again."]
                return None, None
            visitor.version += 1
            current = Visit(self, page, typed, typed.get("button"), argument)
            current.query = query or {}
            visitor.away = None
            target = None
            try:
                self.run(current, visitor)
            except Redirect as leaving:
                if leaving.away:
                    visitor.away = leaving.page
                else:
                    target = leaving.page
            except Exception as error:
                return None, self.failed(error)
            visitor.messages = current.messages
            visitor.said_at = None if target else (page, typed.get("button"))   # moved on: say it at the top
            return target, None


def _multipart(kind, data):
    message = BytesParser(policy=HTTP).parsebytes(b"Content-Type: " + kind.encode("latin-1") + b"\r\n\r\n" + data)
    typed = {}
    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        content = part.get_payload(decode=True) or b""
        filename = part.get_filename()
        value = content.decode("utf-8", "replace") if filename is None else (filename, content)
        if name in typed and filename is not None:
            typed[name] = (typed[name] if isinstance(typed[name], list) else [typed[name]]) + [value]
        else:
            typed.setdefault(name, value)
    return typed


def _query(path):
    return {k: v[0] for k, v in parse_qs(urlsplit(path).query).items()}


def handler(site, public=()):
    """public: the addresses the website is published at. Empty means only this computer."""
    secure = bool(public) and all(a.startswith("https://") for a in public)
    hosts = {urlsplit(a).netloc.lower() for a in public}

    class Handler(BaseHTTPRequestHandler):
        new_cookie = None
        timeout = 30        # a connection that sends nothing is dropped

        def log_message(self, *arguments):
            pass

        def ours(self):
            # Only answer to the website's own address.
            if public:
                return self.headers.get("Host", "").lower() in hosts
            port = self.server.server_address[1]
            return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

        def cookie_name(self):
            if getattr(site.visitors, "stateless", False):     # every copy must know it by one name
                return "hn_visitor"
            return f"hn_visitor_{self.server.server_address[1]}"

        def visitor(self):
            jar = SimpleCookie()
            try:
                jar.load(self.headers.get("Cookie", ""))
            except CookieError:
                pass
            sent = jar.get(self.cookie_name())
            with site.lock:
                visitor, self.new_cookie = site.visitors.find(sent.value if sent else None)
            return visitor

        def keep_in_cookie(self, visitor):
            """On a host that keeps no files, the visitor carries their own values."""
            if getattr(site.visitors, "stateless", False):
                with site.lock:
                    self.new_cookie = site.visitors.pack(visitor)

        def send(self, status, kind, body, location=None):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            if location:
                self.send_header("Location", location)
            if self.new_cookie:
                self.send_header("Set-Cookie", f"{self.cookie_name()}={self.new_cookie}; Path=/; "
                                               "Max-Age=31536000; HttpOnly; SameSite=Lax" + ("; Secure" if secure else ""))
            if secure:
                self.send_header("Strict-Transport-Security", "max-age=31536000")
            self.end_headers()
            self.wfile.write(body)

        def page_name(self):
            """The page asked for and its value, or (None, None)."""
            name, _, rest = urlsplit(self.path).path.strip("/").partition("/")
            name = unquote(name) or "home"
            if name not in site.pages or (name in site.takes) != bool(rest):
                return None, None
            return name, unquote(rest) if rest else None

        def send_html(self, text, status=200):
            self.send(status, "text/html; charset=utf-8", text.encode("utf-8", "replace"))

        def missing(self):
            self.send_html(site.document('<h1>There is no page here</h1><a href="/">Go home</a>'), 404)

        def here(self):
            """This page's own address. One slash at the start, so it can't point at another website."""
            return "/" + self.path.lstrip("/")

        def do_GET(self):
            if urlsplit(self.path).path == "/__version":      # hosts also use it to see the site is up
                return self.send(200, "text/plain", str(site.live).encode())
            if not self.ours():
                return self.send(403, "text/plain", b"Not allowed")
            address = urlsplit(self.path).path
            if address in pictures and pictures[address].is_file():
                path = pictures[address]
                return self.send(200, PICTURE_TYPES[path.suffix.lower()], path.read_bytes())
            if address in downloads and downloads[address].is_file():
                return self.send(200, "application/octet-stream", downloads[address].read_bytes())
            if address in shared and shared[address].is_file():
                path = shared[address]
                kind = {**FILE_TYPES, **FONT_TYPES, **MEDIA_TYPES["video"], **MEDIA_TYPES["audio"]}[path.suffix.lower()]
                return self.send(200, kind, path.read_bytes())
            if address.startswith("/uploads/"):
                return self.send(404, "text/plain", b"Not found")
            name, argument = self.page_name()
            if name is None:
                return self.missing()
            visitor = self.visitor()
            text = site.show(name, visitor, argument, _query(self.path))
            self.keep_in_cookie(visitor)
            self.send_html(text)

        def do_POST(self):
            name, argument = self.page_name()
            try:
                length = int(self.headers.get("Content-Length", 0))
            except ValueError:
                length = -1
            multipart = self.headers.get("Content-Type", "").startswith("multipart/form-data")
            if not self.ours() or not 0 <= length <= (5_000_000 if multipart else 100_000):
                return self.send(403, "text/plain", b"Not allowed")
            data = self.rfile.read(length)
            if multipart:
                typed = _multipart(self.headers["Content-Type"], data)
            else:
                typed = {k: v[0] for k, v in parse_qs(data.decode("utf-8", "replace"),
                                                      keep_blank_values=True).items()}
            if name is None:
                return self.missing()
            visitor = self.visitor()
            if not secrets.compare_digest(typed.get("token", "").encode(), visitor.token.encode()):
                # The website was restarted, or this is not our page: load it afresh.
                return self.send(303, "text/plain", b"", self.here())
            target, problem = site.click(name, typed, visitor, argument, _query(self.path))
            self.keep_in_cookie(visitor)
            if visitor.cookie:      # signed in or out
                self.new_cookie, visitor.cookie = visitor.cookie, None
            if problem:
                return self.send_html(problem, 500)
            if not problem and visitor.away:
                if self.headers.get("X-HN"):    # sent in the background, so the page has to do the leaving
                    self.send_response(200)
                    self.send_header("X-HN-Go", visitor.away)
                    self.send_header("Content-Length", "0")
                    if self.new_cookie:
                        self.send_header("Set-Cookie", f"{self.cookie_name()}={self.new_cookie}; Path=/; "
                                         "Max-Age=31536000; HttpOnly; SameSite=Lax" + ("; Secure" if secure else ""))
                    return self.end_headers()
                return self.send(303, "text/plain", b"", visitor.away)
            if target is None:
                target = self.here()
            elif not target.startswith("/"):
                target = "/" if target == "home" else f"/{quote(target)}"
            self.send(303, "text/plain", b"", target)

    return Handler


def _stamps(files):
    found = {}
    for path in files():
        try:
            found[path] = path.stat().st_mtime_ns
        except OSError:
            pass
    return found


def watch(site, files, rebuild):
    """Builds the website again whenever one of its files is saved."""
    before = _stamps(files)
    while True:
        time.sleep(0.5)
        now = _stamps(files)
        if now == before:
            continue
        before = now
        with site.lock:
            state = remember()
            forget()
            try:
                new, problem = rebuild()
            except Exception as error:
                new, problem = None, str(error)
            if new is None:
                restore(state)
                print(f"{problem}\n", flush=True)
            else:
                site.replace(new)
                print("Updated.", flush=True)
            site.broken = new is None
            site.live = secrets.token_hex(8)


class Server(ThreadingHTTPServer):
    # On Windows, reusing an address would let two websites take the same port.
    allow_reuse_address = os.name != "nt"

    def server_bind(self):
        # The usual version also looks up this computer's name, which can take half a minute on macOS.
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def serve(site, files=None, rebuild=None, idle=None):
    """With idle set there is no window to close, so it stops once no page has asked for anything that long."""
    public = [a.strip().rstrip("/") for a in os.environ.get("HN_PUBLIC_ADDRESS", "").split(",") if a.strip()]
    for address in public:
        parts = urlsplit(address)
        if not parts.netloc or parts.path or not (parts.scheme == "https" or parts.hostname in ("127.0.0.1", "localhost")):
            print("HN_PUBLIC_ADDRESS needs to look like https://example.com")
            return 1
    wanted = os.environ.get("HN_PORT") or (public and os.environ.get("PORT"))
    ports = [int(wanted)] if wanted else [8000] if public else range(8000, 8020)
    if public:
        rebuild = idle = None
    for port in ports:
        try:
            class Noting(handler(site, public)):
                def handle_one_request(self):
                    super().handle_one_request()
                    self.server.asked = time.monotonic()

            server = Server(("0.0.0.0" if public else "127.0.0.1", port), Noting)
            break
        except OSError:
            continue
    else:
        print("I couldn't start the website: the ports I tried are all in use.")
        return 1
    address = f"http://127.0.0.1:{server.server_address[1]}"
    global base
    base = public[0] if public else address
    print(f"Your website is running at {address}\nPress Ctrl+C to stop it.", flush=True)
    if rebuild:
        site.live = secrets.token_hex(8)
        threading.Thread(target=watch, args=(site, files, rebuild), daemon=True).start()
    if not public and not os.environ.get("HN_NO_BROWSER") and (idle or sys.stdout.isatty()):
        threading.Thread(target=webbrowser.open, args=(address,), daemon=True).start()
    if idle:
        server.asked = time.monotonic()

        def stop_when_left():
            while time.monotonic() - server.asked < idle:
                time.sleep(1)
            server.shutdown()

        threading.Thread(target=stop_when_left, daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nWebsite stopped.")
    finally:
        server.server_close()
    return 0
