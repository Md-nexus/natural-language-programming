"""python3 website/make_site.py [--address https://...] [--out folder]     builds the High Native website.

The pages come from docs/, the versions from CHANGELOG.md and the downloads from
website/releases/ plus the current code. Needs the `markdown` package.
"""

import argparse
import datetime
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
        ("ADVANCED", "Building real things", "What to know once programs grow: state, files, safety and going online."),
        ("REFERENCE", "Action reference", "Every action, what it takes and what it gives."),
        ("WEBSITES", "Websites", "Pages, forms, accounts, payments and going online."),
        ("STYLING", "Styling", "Colours, layout and movement."),
        ("BUILD_A_CAR_SITE", "Build a car website", "A step by step lesson."),
        ("BUILD_A_MARKET", "Build a shop till", "A step by step lesson."),
        ("RULEBOOK", "Rulebook", "The rules of the language."),
        ("GRAMMAR", "Grammar", "The exact shape of a valid program."),
        ("AI", "Guide for AI models", "Give this one file to an AI and ask it to build something.")]
# What search engines and sharing cards show for each page.
DESCRIPTIONS = {
    "home": "High Native is a programming language for people who have ideas for software but have never written code.",
    "docs": "High Native documentation: step by step lessons, the action reference, websites, styling and the rules of the language.",
    "download": "Download High Native for Linux, Windows and macOS. Install it with one command, with no other software to set up first.",
    "versions": "High Native versions and changes, newest first, with older downloads for Linux, Windows and macOS.",
    "learn": "Learn High Native from the start: from your first program to your own programs and websites.",
    "reference": "The High Native action reference: every action, what it takes and what it gives, with examples.",
    "websites": "Build websites with High Native: pages, forms, accounts, payments and going online.",
    "styling": "Style High Native websites: colours, layout and movement, with examples you can copy.",
    "build_a_car_site": "Build a car website with High Native, step by step, from an empty folder to a live site.",
    "build_a_market": "Build a shop till with High Native, step by step, with products, a basket and a total.",
    "rulebook": "The High Native rulebook: the rules of the language and how to write a clear program.",
    "grammar": "The High Native grammar: the exact shape of a valid program, for reference.",
    "ai": "A guide for AI models: give this file to an AI model and ask it to build a High Native program.",
    "advanced": "Build bigger High Native programs: values, names, files, website state, safety and publishing.",
    "snippets": "Complete High Native programs to copy: terminal tools, data, desktop windows and websites.",
    "playground": "Try High Native in your browser. Write a program, run it and see the result, with no install.",
}
KEYWORDS = set("set keep keep_for_visitor if or_if otherwise repeat times stop skip try if_it_fails define using "
               "answer for_each in position outside was get from contains is is_not is_more_than is_less_than "
               "is_at_least is_at_most and or not yes no nothing thing give afterwards page section style "
               "movement while today".split())
ON_LIGHT = {"key": "#005a94", "action": "#a84a00", "name": "#9c3f73", "comment": "#5f6368"}
ON_DARK = {"key": "#63c1f2", "action": "#ff9d47", "name": "#f095c2", "comment": "#a5a5a5"}
TOKEN = re.compile(r'(?P<comment>//[^\n]*)|(?P<text>"(?:\\.|[^"\\\n])*")|(?P<word>[^\W\d]\w*)(?P<call>(?=\())?')


def colour(code, shades=ON_LIGHT):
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
        out.append(f'<span style="color:{shades[kind]}">{html.escape(text, quote=False)}</span>')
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


def snippets_page():
    """docs/COOKBOOK.md as a list that can be searched, narrowed by tag and copied from."""
    cards, tags = [], set()
    for part in (ROOT / "docs" / "COOKBOOK.md").read_text(encoding="utf-8").split("\n## ")[1:]:
        title, body = part.split("\n", 1)
        marked = re.search(r"^Tags: (.*)$", body, re.M)[1].split(", ")
        code = re.search(r"```hn\n(.*?)```", body, re.S)[1]
        note = re.sub(r"^Tags: .*$|```hn\n.*?```", "", body, flags=re.M | re.S).strip()
        tags.update(marked)
        cards.append(f'<details class="snip" data-tags="{html.escape(" ".join(marked))}">'
                     f"<summary>{html.escape(title)} <small>{html.escape(', '.join(marked))}</small></summary>"
                     f"{markdown.markdown(note)}<button type=\"button\">Copy</button><pre><code>{colour(code)}</code></pre></details>")
    choices = "".join(f"<option>{html.escape(tag)}</option>" for tag in sorted(tags))
    return ('<style>.snip{border:1px solid #ddd;border-radius:10px;padding:10px 14px;margin:10px 0;background:#fff}'
            '.snip summary{cursor:pointer;font-weight:700}.snip small{font-weight:400;color:#555}'
            '.snip-find{display:flex;flex-wrap:wrap;gap:8px}.snip-find input{flex:1;min-width:12em;padding:8px}</style>'
            '<div class="snip-find"><input id="snip-words" type="search" placeholder="Search snippets" aria-label="Search snippets">'
            f'<select id="snip-tag" aria-label="Topic"><option value="">All topics</option>{choices}</select></div>'
            '<p id="snip-none" hidden>Nothing matches. Try fewer words.</p>' + "".join(cards) +
            """<script>
(() => {
  const words = document.getElementById("snip-words"), tag = document.getElementById("snip-tag"), all = [...document.querySelectorAll(".snip")];
  const find = () => {
    const wanted = words.value.toLowerCase().split(/\\s+/).filter(Boolean);
    let shown = 0;
    for (const s of all) {
      s.hidden = !wanted.every((w) => s.textContent.toLowerCase().includes(w)) || (tag.value && !s.dataset.tags.split(" ").includes(tag.value));
      if (!s.hidden) shown++;
    }
    document.getElementById("snip-none").hidden = shown > 0;
  };
  words.oninput = find; tag.onchange = find;
  for (const s of all) s.querySelector("button").onclick = (e) =>
    navigator.clipboard.writeText(s.querySelector("pre").textContent).then(() => { e.target.textContent = "Copied"; });
})();
</script>""")


def ai_guide():
    """The one file to give an AI model: the guide, then every complete program."""
    guide, cookbook = ((ROOT / "docs" / name).read_text(encoding="utf-8") for name in ("AI.md", "COOKBOOK.md"))
    return guide + "\n## Complete programs\n" + cookbook[cookbook.index("\n## "):]


def publish_site(out, values, linux_sum=None, deb_sum=None):
    """Publishes website/site.hn, with a page for each document, at the addresses the site has always had."""
    from highnative.publish import publish

    program = (HERE / "site.hn").read_text(encoding="utf-8")
    targets = {"home": "index.html", "docs": "docs/index.html", "download": "download.html", "versions": "versions.html", "snippets": "snippets.html"}
    # The sample sits in half a page, so comments at the end of a line go above it.
    sample = re.sub(r"(?m)^(.*\S)[ \t]+(//.*)$", r"\2\n\1", (ROOT / "examples" / "coffee_shop.hn").read_text(encoding="utf-8"))
    fragments = {"sample.html": "<pre><code>" + colour(sample, ON_DARK) + "</code></pre>",
                 "snippets.html": snippets_page(),
                 "versions.html": convert((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))}
    fragments["linux.html"] = "" if not linux_sum else (
        f'<p>64-bit Linux, with Python inside: <a href="/downloads/{linux_bundle()}">{linux_bundle()}</a></p>'
        f"<p>SHA-256:</p><pre><code>{linux_sum}</code></pre>")
    if deb_sum:
        fragments["linux.html"] += (
            f'<p>Debian and Ubuntu, 64-bit: <a href="/downloads/{linux_deb()}">{linux_deb()}</a>. Install it with '
            f"<code>sudo apt install ./{linux_deb()}</code></p><p>SHA-256:</p><pre><code>{deb_sum}</code></pre>")
    listed = []
    for name, title, about in DOCS:
        page = name.lower()
        targets[page] = f"docs/{page}.html"
        fragments[f"doc_{page}.html"] = convert((ROOT / "docs" / f"{name}.md").read_text(encoding="utf-8"))
        program += (f'\npage {page} {{\n    page_title("{title} | High Native");\n    page_icon("mark.png");\n    top_of_page();\n'
                    f'    main_area {{ use_file("doc_{page}.html"); }}\n    bottom_of_page();\n}}\n')
        listed.append(f'        card {{ link("{title}", to: {page}); show("{about}"); }}\n')
    listed.append('        card { link("Snippets", to: snippets); show("Complete programs to copy."); }\n')
    listed.append(f'        card {{ link("One file for AI models", to: "{values["ADDRESS"]}/llms-full.txt"); show("The AI guide and every snippet together."); }}\n')
    program += ('\npage docs {\n    page_title("Documentation | High Native");\n    page_icon("mark.png");\n    top_of_page();\n'
                '    main_area {\n        heading("Documentation");\n' + "".join(listed) + '    }\n    bottom_of_page();\n}\n')
    for word, value in values.items():
        program = program.replace(f"__{word}__", value)

    with tempfile.TemporaryDirectory() as scratch:
        source, made = Path(scratch) / "source", Path(scratch) / "made"
        source.mkdir()
        (source / "site.hn").write_text(program, encoding="utf-8")
        shutil.copy(ROOT / "assets" / "icons" / "leaf_background.png", source / "leaf.png")
        shutil.copy(ROOT / "assets" / "icons" / "mark.png", source / "mark.png")
        for name, text in fragments.items():
            (source / name).write_text(text, encoding="utf-8")
        worked, told = publish(source / "site.hn", made)
        if not worked:
            raise SystemExit(told)
        for folder in ("pictures", "files"):
            if (made / folder).is_dir():
                shutil.copytree(made / folder, out / folder)
        shutil.copy(made / "404.html", out / "404.html")    # shown at any depth, so its links stay as they are
        for page, target in targets.items():
            written = made / ("index.html" if page == "home" else f"{page}/index.html")
            up = "../" * target.count("/")

            def relative(found):
                path, mark, place = found[2].partition("#")
                path = targets.get(path or "home", path)
                return f'{found[1]}="{up}{path}{mark}{place}"'

            text = written.read_text(encoding="utf-8").replace(f'href="{values["ADDRESS"]}/', 'href="/')
            text = re.sub(r'(href|src)="/(?!/)([^"]*)"', relative, text)
            # Search engines: the address of each page, a description, sharing tags and structured data.
            # Cloudflare Pages sends .html addresses to the address without .html, so the canonical is that one.
            page_address = f'{values["ADDRESS"]}/' + (
                "" if target == "index.html" else re.sub(r'(index\.html|\.html)$', '', target))
            title = re.search(r"<title>(.*?)</title>", text, re.S)
            title = html.unescape(title.group(1)) if title else "High Native"
            description = DESCRIPTIONS[page]
            head = f'<link rel="canonical" href="{html.escape(page_address)}">'
            if 'name="description"' not in text:
                head += f'<meta name="description" content="{html.escape(description)}">'
            image = f'{values["ADDRESS"]}/pictures/mark.png'
            head += "".join(
                f'<meta property="{name}" content="{html.escape(value)}">' for name, value in (
                    ("og:type", "website"), ("og:site_name", "High Native"), ("og:title", title),
                    ("og:description", description), ("og:url", page_address), ("og:image", image)))
            head += "".join(
                f'<meta name="{name}" content="{html.escape(value)}">' for name, value in (
                    ("twitter:card", "summary"), ("twitter:title", title),
                    ("twitter:description", description), ("twitter:image", image)))
            site = {"@type": "WebSite", "name": "High Native", "url": f'{values["ADDRESS"]}/'}
            if page == "home":
                schema = {"@context": "https://schema.org", "@graph": [
                    {**site, "description": description},
                    {"@type": "SoftwareApplication", "name": "High Native", "url": f'{values["ADDRESS"]}/',
                     "description": description, "applicationCategory": "DeveloperApplication",
                     "operatingSystem": "Linux, Windows, macOS",
                     "downloadUrl": f'{values["ADDRESS"]}/download',
                     "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}]}
            else:
                crumbs = [("Home", f'{values["ADDRESS"]}/')]
                if page == "docs" or page in [name.lower() for name, _, _ in DOCS]:
                    crumbs.append(("Documentation", f'{values["ADDRESS"]}/docs/'))
                short = title[:-len(" | High Native")] if title.endswith(" | High Native") else title
                if page != "docs":
                    crumbs.append((short, page_address))
                schema = {"@context": "https://schema.org", "@graph": [
                    {"@type": "WebPage", "name": short, "description": description,
                     "url": page_address, "isPartOf": site},
                    {"@type": "BreadcrumbList", "itemListElement": [
                        {"@type": "ListItem", "position": i, "name": label, "item": url}
                        for i, (label, url) in enumerate(crumbs, 1)]}]}
            head += f'<script type="application/ld+json">{json.dumps(schema, indent=2)}</script>'
            text = text.replace("</head>", head + "</head>", 1)
            (out / target).parent.mkdir(parents=True, exist_ok=True)
            (out / target).write_text(text, encoding="utf-8")
    # The sitemap lists every public page, at the address search engines see without a redirect.
    pages = [("", 1.0), ("docs/", 0.8), ("download", 0.6), ("versions", 0.5), ("snippets", 0.8), ("playground/", 0.7)]
    pages += [(f"docs/{name.lower()}", 0.8) for name, _, _ in DOCS]
    changed = datetime.date.today().isoformat()
    (out / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f'  <url>\n    <loc>{values["ADDRESS"]}/{path}</loc>\n'
                  f'    <lastmod>{changed}</lastmod>\n    <priority>{rank}</priority>\n  </url>\n'
                  for path, rank in pages)
        + '</urlset>\n', encoding="utf-8")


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


def linux_bundle():
    return f"highnative-{__version__}-linux-x86_64.tar.gz"


def linux_deb():
    return f"highnative_{__version__}_amd64.deb"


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
    for pattern in ("*.tar.gz", "*.deb"):        # made by packaging/standalone.py and packaging/deb.py
        for old in (HERE / "releases").glob(pattern):    # older ones stay, so their links keep working
            shutil.copy(old, folder / old.name)
    wheels = sorted(folder.glob("*.whl"), key=version_of, reverse=True)
    sums = {w.name: hashlib.sha256(w.read_bytes()).hexdigest()
            for w in [*wheels, *folder.glob("*.tar.gz"), *folder.glob("*.deb")]}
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
        text = text.replace("__ADDRESS__", address).replace("__VERSION__", __version__).replace("__SHA256__", sums[current]).replace("__LINUX_SHA256__", sums.get(linux_bundle(), ""))
        (out / script).write_text(text, encoding="utf-8", newline="\n")

    shutil.copy(HERE / "site.hn", out / "site.hn")     # the website links to its own program
    shutil.copy(ROOT / "llms.txt", out / "llms.txt")
    shutil.copy(ROOT / "LICENSE", out / "license.txt")
    shutil.copytree(ROOT / "docs" / "images", out / "docs" / "images")
    (out / "highnative").mkdir()     # the grammar page links to it
    shutil.copy(ROOT / "highnative" / "grammar.lark", out / "highnative" / "grammar.lark")
    # Search engines: the crawler rules and Google's site check file. The sitemap is made in publish_site.
    (out / "robots.txt").write_text(
        f'User-agent: *\nAllow: /\n\nSitemap: {address}/sitemap.xml\n', encoding="utf-8")
    shutil.copy(HERE / "google71c75006e415e0df.html", out / "google71c75006e415e0df.html")
    # Cloudflare Pages sends .html addresses to the address without .html; Google wants this one as it is.
    (out / "_redirects").write_text(
        "/google71c75006e415e0df.html /google71c75006e415e0df 200\n", encoding="utf-8")

    (out / "docs").mkdir(exist_ok=True)
    for name, _, _ in DOCS:
        text = (ROOT / "docs" / f"{name}.md").read_text(encoding="utf-8")
        for example in re.findall(r"\]\(\.\./examples/([\w.]+)\)", text):
            (out / "examples").mkdir(exist_ok=True)
            shutil.copy(ROOT / "examples" / example, out / "examples" / example)
    for name in ("docs/AI.md", "llms-full.txt"):                      # llms.txt points to the plain files
        (out / name).write_text(ai_guide(), encoding="utf-8")
    for name in ("LEARN.md", "REFERENCE.md"):
        shutil.copy(ROOT / "docs" / name, out / "docs" / name)
    publish_site(out, {"ADDRESS": address, "VERSION": __version__, "WHEEL": current, "SHA256": sums[current]},
                 sums.get(linux_bundle()), sums.get(linux_deb()))

    build_playground(out / "playground")
    inside = out / "playground" / "index.html"
    page_address = f"{address}/playground/"
    description = DESCRIPTIONS["playground"]
    head = (f'<meta name="description" content="{html.escape(description)}">'
            f'<link rel="canonical" href="{html.escape(page_address)}">'
            + "".join(f'<meta property="{n}" content="{html.escape(v)}">' for n, v in (
                ("og:type", "website"), ("og:site_name", "High Native"), ("og:title", "High Native playground"),
                ("og:description", description), ("og:url", page_address),
                ("og:image", f"{address}/pictures/mark.png")))
            + "".join(f'<meta name="{n}" content="{html.escape(v)}">' for n, v in (
                ("twitter:card", "summary"), ("twitter:title", "High Native playground"),
                ("twitter:description", description), ("twitter:image", f"{address}/pictures/mark.png")))
            + '<script type="application/ld+json">' + json.dumps({
                "@context": "https://schema.org", "@type": "WebPage", "name": "High Native playground",
                "description": description, "url": page_address,
                "isPartOf": {"@type": "WebSite", "name": "High Native", "url": f"{address}/"}}, indent=2)
            + "</script>")
    text = inside.read_text(encoding="utf-8").replace(
        "<h1>High Native playground</h1>", '<h1><a href="../index.html">High Native</a> playground</h1>')
    inside.write_text(text.replace("</head>", head + "</head>", 1), encoding="utf-8")
    # The 404 page must not be indexed by search engines.
    missing = out / "404.html"
    missing.write_text(missing.read_text(encoding="utf-8").replace(
        "<head>", '<head><meta name="robots" content="noindex">', 1), encoding="utf-8")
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
