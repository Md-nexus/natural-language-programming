"""python3 website/make_site.py [--address https://...] [--out folder]     builds the High Native website.

The pages come from docs/, the versions from CHANGELOG.md and the downloads from
website/releases/ plus the current code. Needs the `markdown` package.
"""

import argparse
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(ROOT / "playground")]
from highnative import __version__  # noqa: E402
from build import build as build_playground  # noqa: E402

LOCAL = "http://127.0.0.1:8766"
# Documents on the website, in the order they are listed.
DOCS = [("LEARN", "Learn High Native", "Start here: from nothing to your own programs and websites."),
        ("REFERENCE", "Action reference", "Every action, what it takes and what it gives."),
        ("WEBSITES", "Websites", "Pages, forms, accounts, payments and going online."),
        ("STYLING", "Styling", "Colours, layout and movement."),
        ("BUILD_A_CAR_SITE", "Build a car website", "A step by step lesson."),
        ("BUILD_A_MARKET", "Build a shop till", "A step by step lesson."),
        ("RULEBOOK", "Rulebook", "The rules of the language."),
        ("GRAMMAR", "Grammar", "The exact shape of a valid program."),
        ("AI", "Guide for AI models", "Give this one file to an AI and ask it to build something.")]
KEYWORDS = set("set keep keep_for_visitor if or_if otherwise repeat times stop skip try if_it_fails define using "
               "answer for_each in position outside was get from contains is is_not is_more_than is_less_than "
               "is_at_least is_at_most and or not yes no nothing thing give afterwards page section style "
               "movement while today".split())
TOKEN = re.compile(r'(?P<comment>//[^\n]*)|(?P<text>"(?:\\.|[^"\\\n])*")|(?P<word>[^\W\d]\w*)(?P<call>(?=\())?')


def colour(code):
    """High Native source as HTML: blue keywords, orange actions, pink names and values."""
    out, last = [], 0
    for found in TOKEN.finditer(code):
        out.append(html.escape(code[last:found.start()], quote=False))
        text = found.group(0)
        if found.group("comment"):
            kind = "comment"
        elif found.group("text"):
            kind = "name"
        elif text in KEYWORDS:
            kind = "key"
        else:
            kind = "action" if found.group("call") is not None else "name"
        out.append(f'<span class="{kind}">{html.escape(text, quote=False)}</span>')
        last = found.end()
    out.append(html.escape(code[last:], quote=False))
    return "".join(out)


def convert(text):
    """Markdown as HTML, with High Native coloured and links between documents working."""
    body = markdown.markdown(text, extensions=["fenced_code", "tables", "toc"])
    body = re.sub(r'<code class="language-hn">(.*?)</code>',
                  lambda m: f"<code>{colour(html.unescape(m.group(1)))}</code>", body, flags=re.S)
    names = "|".join(name for name, _, _ in DOCS)
    return re.sub(rf'href="({names})\.md(#[^"]*)?"',
                  lambda m: f'href="{m.group(1).lower()}.html{m.group(2) or ""}"', body)


def page(out, address, title, body):
    """Writes one page. Links are relative, so the site works from any folder or server."""
    up = "../" * address.count("/")
    links = "".join(f'<a href="{up}{to}">{label}</a>' for label, to in (
        ("Docs", "docs/index.html"), ("Download", "download.html"), ("Versions", "versions.html"),
        ("Playground", "playground/index.html")))
    place = out / address
    place.parent.mkdir(parents=True, exist_ok=True)
    place.write_text(f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="icon" href="{up}logo.png">
<link rel="stylesheet" href="{up}site.css">
</head>
<body>
<header><a class="brand" href="{up}index.html"><img src="{up}logo.png" alt="">High Native</a><nav>{links}</nav></header>
<main>
{body}
</main>
<footer>High Native {__version__} is early and may change. <a href="{up}license.txt">Source-available licence</a>.</footer>
</body>
</html>
""", encoding="utf-8")


def make_wheel(folder):
    """Builds the current code into a wheel in `folder`."""
    # setuptools reuses build/, which could carry files that no longer exist.
    shutil.rmtree(ROOT / "build", ignore_errors=True)
    command = (["uv", "build", "--wheel", "--quiet", "--out-dir", str(folder)] if shutil.which("uv")
               else [sys.executable, "-m", "pip", "wheel", "--quiet", "--no-deps", "--wheel-dir", str(folder), "."])
    subprocess.run(command, cwd=ROOT, check=True)
    shutil.rmtree(ROOT / "build", ignore_errors=True)
    shutil.rmtree(ROOT / "highnative.egg-info", ignore_errors=True)
    return Path(folder) / f"highnative-{__version__}-py3-none-any.whl"


def version_of(wheel):
    return tuple(int(n) if n.isdigit() else 0 for n in wheel.name.split("-")[1].split("."))


def downloads(out):
    """Puts every released wheel, and the current one, in downloads/. Newest first."""
    folder = out / "downloads"
    folder.mkdir(parents=True, exist_ok=True)
    for old in (HERE / "releases").glob("*.whl"):
        shutil.copy(old, folder / old.name)
    if not (folder / f"highnative-{__version__}-py3-none-any.whl").exists():
        with tempfile.TemporaryDirectory() as scratch:
            wheel = make_wheel(scratch)
            shutil.copy(wheel, folder / wheel.name)
    wheels = sorted(folder.glob("*.whl"), key=version_of, reverse=True)
    sums = {w.name: hashlib.sha256(w.read_bytes()).hexdigest() for w in wheels}
    (folder / "SHA256SUMS.txt").write_text("".join(f"{s}  {n}\n" for n, s in sums.items()), encoding="utf-8")
    return sums


def build(out=HERE / "dist", address=LOCAL):
    out, address = Path(out).resolve(), address.rstrip("/")
    if out.exists():
        if not (out / ".hn_website").is_file() and any(out.iterdir()):
            raise SystemExit(f"{out} has other things in it. Choose an empty folder.")
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / ".hn_website").write_text("Made by website/make_site.py.\n", encoding="utf-8")

    sums = downloads(out)
    current = f"highnative-{__version__}-py3-none-any.whl"
    for script in ("install.sh", "install.ps1"):
        text = (HERE / script).read_text(encoding="utf-8")
        text = text.replace("__ADDRESS__", address).replace("__VERSION__", __version__).replace("__SHA256__", sums[current])
        (out / script).write_text(text, encoding="utf-8", newline="\n")

    shutil.copy(HERE / "site.css", out / "site.css")
    shutil.copy(ROOT / "assets" / "icons" / "highNativeLeafEmblem.png", out / "logo.png")
    shutil.copy(ROOT / "llms.txt", out / "llms.txt")
    shutil.copy(ROOT / "LICENSE", out / "license.txt")
    shutil.copytree(ROOT / "docs" / "images", out / "docs" / "images")
    (out / "highnative").mkdir()     # the grammar page links to it
    shutil.copy(ROOT / "highnative" / "grammar.lark", out / "highnative" / "grammar.lark")

    for name, title, _ in DOCS:
        text = (ROOT / "docs" / f"{name}.md").read_text(encoding="utf-8")
        for example in re.findall(r"\]\(\.\./examples/([\w.]+)\)", text):
            (out / "examples").mkdir(exist_ok=True)
            shutil.copy(ROOT / "examples" / example, out / "examples" / example)
        page(out, f"docs/{name.lower()}.html", f"{title} | High Native", convert(text))
    shutil.copy(ROOT / "docs" / "AI.md", out / "docs" / "AI.md")     # llms.txt points to the plain files
    for name in ("LEARN.md", "REFERENCE.md"):
        shutil.copy(ROOT / "docs" / name, out / "docs" / name)
    listed = "".join(f'<li><a href="{n.lower()}.html">{t}</a><br>{d}</li>' for n, t, d in DOCS)
    page(out, "docs/index.html", "Documentation | High Native", f'<h1>Documentation</h1><ul class="cards">{listed}</ul>')

    sample = colour((ROOT / "examples" / "coffee_shop.hn").read_text(encoding="utf-8"))
    install = f"""<h3>Linux and macOS</h3>
<pre class="command"><code>curl -fsSL {address}/install.sh | sh</code></pre>
<h3>Windows (PowerShell)</h3>
<pre class="command"><code>irm {address}/install.ps1 | iex</code></pre>"""
    page(out, "index.html", "High Native: a language you can read before you learn it", f"""
<h1>A programming language you can read before you learn it.</h1>
<p>High Native is for people who have ideas for software but have never written code.
It reads close to how we speak, and keeps the structure of real code.</p>
<p><a class="button" href="download.html">Download {__version__}</a> <a class="button plain" href="playground/index.html">Try it in your browser</a></p>
<pre><code>{sample}</code></pre>
<h2>Start</h2>
<ul class="cards">
<li><a href="docs/learn.html">Learn</a><br>From nothing to your own programs.</li>
<li><a href="docs/reference.html">Look up</a><br>Every action in one place.</li>
<li><a href="docs/build_a_market.html">Build</a><br>A shop till, step by step.</li>
</ul>""")

    page(out, "download.html", "Download | High Native", f"""
<h1>Download High Native {__version__}</h1>
<p>You need <a href="https://www.python.org/downloads/">Python 3.10 or newer</a>. Nothing needs administrator rights.</p>
{install}
<p>Then check it with <code>hn --version</code>. To run <code>.hn</code> files by double-clicking them: <code>hn --setup</code>.</p>
<h2>By hand</h2>
<p><a href="downloads/{current}">{current}</a>, then <code>pip install {current}</code> in a virtual environment.</p>
<p>SHA-256: <code class="sum">{sums[current]}</code></p>
<h2>Remove it</h2>
<p>Run <code>hn --remove-setup</code>. Then delete the folder <code>~/.high-native</code> and the file <code>~/.local/bin/hn</code>
(on Windows, delete <code>%LOCALAPPDATA%\\HighNative</code>).</p>""")

    notes = convert((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
    files = "".join(f'<li><a href="downloads/{n}">{n}</a><br><code class="sum">{s}</code></li>' for n, s in sums.items())
    page(out, "versions.html", "Versions | High Native", f"{notes}<h2>All files</h2><ul>{files}</ul>")

    build_playground(out / "playground")
    inside = out / "playground" / "index.html"
    inside.write_text(inside.read_text(encoding="utf-8").replace(
        "<h1>High Native playground</h1>", '<h1><a href="../index.html">High Native</a> playground</h1>'), encoding="utf-8")
    # The playground's headers apply to its own folder only.
    headers = json.loads((out / "playground" / "vercel.json").read_text(encoding="utf-8"))["headers"][0]["headers"]
    (out / "playground" / "vercel.json").unlink()
    (out / "vercel.json").write_text(json.dumps(
        {"trailingSlash": True, "headers": [{"source": "/playground/(.*)", "headers": headers}]}, indent=2), encoding="utf-8")
    # Cloudflare Pages reads _headers only at the top of the site.
    (out / "playground" / "_headers").unlink()
    (out / "_headers").write_text("/playground/*\n" + "".join(f"  {h['key']}: {h['value']}\n" for h in headers),
                                  encoding="utf-8")
    return out


if __name__ == "__main__":
    options = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    options.add_argument("--address", default=os.environ.get("HN_SITE_ADDRESS") or LOCAL)
    options.add_argument("--out", default=HERE / "dist")
    chosen = options.parse_args()
    print(build(chosen.out, chosen.address))
