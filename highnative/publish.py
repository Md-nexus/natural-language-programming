"""Gets a website ready to put online.

A website that only shows things becomes plain files, which any host can serve. One that
keeps or receives anything becomes a small server package, for a host that runs Python.
"""

import re
import shutil
import tempfile
from pathlib import Path
from urllib.parse import unquote

from . import web
from .visitors import Visitors

PACKAGE = Path(__file__).resolve().parent
MARK = ".hn_publish"      # a folder made here, so it is safe to write over
# Anything in the translated program that needs a server while people use it.
NEEDS_SERVER = {
    r"web\.button\(": "it has buttons",
    r"web\.(\w+_box|drop_down|radio_buttons|checkbox|check_list|slider)\(": "it has boxes to fill in",
    r"\b_store\.keep\(": "it keeps values",
    r"\b_visitor\[": "it keeps values for each visitor",
    r"lib\.(signed_in_name|sign_\w+)\(": "it has accounts",
    r"lib\.address_value\(": "it reads the page address",
    r"lib\.(change_password|delete_account|send_reset_code|reset_password)\(": "it has accounts",
    r"lib\.(start_payment|take_payment)\(": "it takes payments",
    r"lib\.environment_value\(": "it reads settings that may be secret",
    r"lib\.(run_sql|write_file|add_to_file|write_csv|send_email|send_web)\(": "it saves or sends things",
}
ALWAYS = {".hn", ".py", ".css", ".js", ".html", ".vtt", ".pdf", *web.PICTURE_TYPES, *web.FONT_TYPES,
          *web.MEDIA_TYPES["video"], *web.MEDIA_TYPES["audio"]}
NAMED = {".txt", ".csv", ".json", ".md"}       # copied only when the program mentions them
PRIVATE = (".kept.json", ".visitors.json", ".accounts.json", ".payments.json")

START = '''"""Starts the published website."""

import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
data = Path(os.environ.get("HN_DATA") or HERE / "data").resolve()

if not os.environ.get("HN_PUBLIC_ADDRESS"):
    sys.exit("Set HN_PUBLIC_ADDRESS to your website's address, such as https://example.com")

# The program is copied next to what it saves. Files it may have changed are left as they are.
for source in (HERE / "app").rglob("*"):
    target = data / source.relative_to(HERE / "app")
    if source.is_file() and not (target.exists() and source.suffix in (".txt", ".csv", ".json", ".md")):
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)

sys.path.insert(0, str(HERE))
from highnative.__main__ import main

os.chdir(data)
sys.exit(main([str(data / PROGRAM)]))
'''

REQUIREMENTS = 'lark\nregex\ntzdata; sys_platform == "win32"\n'

DOCKERFILE = '''FROM python:3.12-slim
WORKDIR /srv
COPY . .
RUN pip install --no-cache-dir -r requirements.txt
ENV HN_DATA=/data PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["python", "start.py"]
'''

GUIDE = '''# Putting this website online

It needs a host that runs Python or Docker **and keeps a disk**: a VPS (Hostinger VPS, for example),
or an app host with a persistent disk (such as Render, Railway or Fly.io).
It will not work on static or shared web hosting, and hosts that forget files between requests
(such as Vercel) would lose everything it saves. Vercel can build the Dockerfile here, but do not
deploy it there: its instances keep no files.

Settings to give the host:

- `HN_PUBLIC_ADDRESS`: the address people visit, such as `https://example.com`. Use HTTPS.
- `HN_DATA`: a folder on the persistent disk (the Dockerfile uses `/data`; mount the disk there).
- `HN_PAYMENTS`: your payment plug-in file, if the website takes payments.
- `HN_EMAIL_...` and any keys the program reads with `environment_value`.

With Docker:

    docker build -t mysite .
    docker run -d -p 8000:8000 -v mysite-data:/data -e HN_PUBLIC_ADDRESS=https://example.com mysite

Without Docker:

    pip install -r requirements.txt
    HN_PUBLIC_ADDRESS=https://example.com python start.py

The program listens on port 8000 (or `PORT`). On your own server, put something that provides HTTPS
in front of it, such as Caddy (`caddy reverse-proxy --from example.com --to :8000`).
Back up the data folder: it holds the accounts and everything saved.
'''


def _fresh(out):
    """An empty folder to write into. Saved data from trying the package here is left alone."""
    if out.exists():
        if not out.is_dir() or (any(out.iterdir()) and not (out / MARK).is_file()):
            return False
        for item in out.iterdir():
            if item.name != "data":
                shutil.rmtree(item) if item.is_dir() and not item.is_symlink() else item.unlink()
    out.mkdir(parents=True, exist_ok=True)
    (out / MARK).write_text("Made by hn --publish. Publishing again replaces what is here.\n", encoding="utf-8")
    return True


def _project(folder, sources):
    """The files of the program's folder that the website needs."""
    said = "\n".join(sources.values())
    for path in sorted(folder.rglob("*")):
        parts = path.relative_to(folder).parts
        if (path.is_symlink() or not path.is_file() or path.name.endswith(PRIVATE)
                or any(p.startswith(".") or p in ("uploads", "__pycache__", "node_modules", "venv") for p in parts)
                or any((folder.joinpath(*parts[:n]) / MARK).is_file() for n in range(1, len(parts)))):
            continue
        suffix = path.suffix.lower()
        if suffix == ".hn" and path not in sources:      # another program that happens to be here
            continue
        if suffix in ALWAYS or (suffix in NAMED and path.name in said):
            yield path, path.relative_to(folder)


def publish(program, out=None, server=False):
    """Returns (worked, what to tell the person)."""
    from .__main__ import start, translate
    from . import runtime

    program = Path(program).resolve()
    if not program.is_file():
        return False, f"I can't find {program.name}."
    compiler, code, problem = translate(program)
    if problem:
        return False, problem
    if not compiler.pages:
        return False, "Only a website can be published, and this program has no pages."
    out = Path(out).resolve() if out else program.with_name(program.stem + "_published")
    if out == program.parent or out in program.parents:
        return False, "Publish into a new folder, not the one that holds your program."
    why = list(dict.fromkeys(reason for pattern, reason in NEEDS_SERVER.items() if re.search(pattern, code)))
    if server or why:
        return _server(program, compiler, out, why)
    web.forget()
    with tempfile.TemporaryDirectory() as scratch:
        namespace = start(compiler, code, runtime.Store(Path(scratch) / "none.kept.json"))
        return _static(compiler, namespace, out, Path(scratch))


def _server(program, compiler, out, why):
    files = list(_project(program.parent, compiler.sources))
    if not _fresh(out):
        return False, f"{out} already has other things in it. Choose an empty folder."
    for path, relative in files:
        (out / "app" / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, out / "app" / relative)
    shutil.copytree(PACKAGE, out / "highnative", ignore=shutil.ignore_patterns("__pycache__"))
    (out / "requirements.txt").write_text(REQUIREMENTS, encoding="utf-8")
    (out / "start.py").write_text(START.replace("data / PROGRAM", f"data / {program.name!r}"), encoding="utf-8")
    (out / "Dockerfile").write_text(DOCKERFILE, encoding="utf-8")
    (out / "Procfile").write_text("web: python start.py\n", encoding="utf-8")
    (out / ".dockerignore").write_text("data\n**/__pycache__\n", encoding="utf-8")
    (out / "PUBLISH.md").write_text(GUIDE, encoding="utf-8")
    reason = f" because {', '.join(why)}" if why else ""
    listed = "\n".join(f"  {relative.as_posix()}" for _, relative in files)
    return True, (f"Made a server package in {out}{reason}.\nIt includes these files of yours:\n{listed}\n"
                  "Read PUBLISH.md in that folder for how to put it online.")


def _static(compiler, namespace, out, scratch):
    from .__main__ import website
    site = website(compiler, namespace)
    site.static = True
    site.visitors = Visitors(scratch / "none.visitors.json", {})
    visitor = site.visitors.find(None)[0]
    pages, waiting = {}, ["/"] + [f"/{name}" for name in site.pages if name != "home" and name not in site.takes]
    try:
        while waiting:
            address = waiting.pop(0)
            if address in pages:
                continue
            name, _, value = address.strip("/").partition("/")
            name, value = unquote(name) or "home", unquote(value)
            if name not in site.pages or (name in site.takes) != bool(value):
                continue
            if value in (".", "..") or any(c in value for c in '<>:"/\\|?*'):
                return False, f'The page {name}("{value}") can\'t be made into a file. Use a simpler value.'
            pages[address] = (name, value, site.show(name, visitor, value or None))
            waiting += [link for link in re.findall(r'href="(/[^"#?]*)', pages[address][2])
                        if not link.startswith(("//", "/pictures/", "/files/", "/downloads/"))]
            if len(pages) > 2000:
                return False, "This website has more than 2000 pages, so I stopped."
    except Exception as error:
        from .__main__ import explain
        return False, explain(error, compiler).report(compiler.sources)
    if not _fresh(out):
        return False, f"{out} already has other things in it. Choose an empty folder."
    for name, value, text in pages.values():
        place = out if name == "home" else out / name / value
        place.mkdir(parents=True, exist_ok=True)
        (place / "index.html").write_text(text, encoding="utf-8")
    for address, path in {**web.pictures, **web.shared, **web.downloads}.items():
        target = out / unquote(address).lstrip("/")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
    (out / "404.html").write_text(site.document('<h1>There is no page here</h1><a href="/">Go home</a>'), encoding="utf-8")
    return True, (f"Made {len(pages)} page{'' if len(pages) == 1 else 's'} of plain files in {out}.\n"
                  "Upload what is inside that folder to any host: Cloudflare Pages, Vercel, Netlify, or the "
                  "public_html folder of ordinary web hosting. Put it at the top of a domain, not in a sub-folder.\n"
                  "Dates, random choices and anything fetched from the web stay as they were just now.")
