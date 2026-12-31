"""Draws example.svg, the colour-coded program shown in the README."""
import re
from html import escape
from pathlib import Path

CODE = '''set menu = { "coffee": $3, "tea": $2, "cake": $4 };
set total = $0;

show(menu);

repeat {
    set item = ask_choice("What would you like?", from: menu);
    set total = total + menu[item];
    if (not confirm("Anything else?")) { stop; }
}

show("That is {total}. Thank you!");'''

KEYWORDS = {"set", "repeat", "if", "not", "stop", "otherwise", "keep"}
TOKEN = re.compile(r'("[^"]*"|\$\d+|\w+|\s+|.)')


def colour(token, rest):
    if token in KEYWORDS:
        return "#0072B2"
    if re.match(r"\w+$", token) and rest.startswith("("):
        return "#D55E00"
    if token[0] in '"$' and len(token) > 1 or re.match(r"[A-Za-z_]", token):
        return "#CC79A7"
    return "#111111"


rows = []
for number, line in enumerate(CODE.split("\n")):
    spans, place = "", 0
    for token in TOKEN.findall(line):
        place += len(token)
        spans += f'<tspan fill="{colour(token, line[place:])}">{escape(token)}</tspan>'
    rows.append(f'<text x="28" y="{74 + number * 26}" xml:space="preserve">{spans}</text>')
height = 74 + len(rows) * 26
Path(__file__).with_name("example.svg").write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="680" height="{height}" viewBox="0 0 680 {height}">\n'
    f'<rect x="1" y="1" width="678" height="{height - 2}" rx="12" fill="#FFFFFF" stroke="#D0D0D7" stroke-width="2"/>\n'
    '<circle cx="28" cy="26" r="6" fill="#D55E00"/><circle cx="48" cy="26" r="6" fill="#CC79A7"/><circle cx="68" cy="26" r="6" fill="#009E73"/>\n'
    '<g font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="15">\n'
    + "\n".join(rows) + "\n</g>\n</svg>\n")
