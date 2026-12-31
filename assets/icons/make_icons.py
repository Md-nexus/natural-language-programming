"""Draws the icon files used by `hn.py --setup`. Run again after changing the emblem or the file picture.

Needs Pillow and GdkPixbuf (both come with Ubuntu). The results are committed, so users need neither.
"""

from pathlib import Path

import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = HERE.parent.parent / "highnative" / "icons"

# A globe in the bottom right corner marks a website.
GLOBE = """  <g fill="none" stroke="#0072B2" stroke-width="7">
    <circle cx="194" cy="198" r="54" fill="#FFFFFF" stroke-width="9"/>
    <ellipse cx="194" cy="198" rx="23" ry="54"/>
    <path d="M140 198H248M149 169H239M149 227H239"/>
  </g>
</svg>
"""


# A prompt in the bottom right corner marks a program.
PROMPT = """  <g fill="none" stroke="#FFFFFF" stroke-width="11" stroke-linecap="round" stroke-linejoin="round">
    <rect x="136" y="148" width="116" height="100" rx="20" fill="#111111" stroke-width="6"/>
    <path d="M162 176L188 198L162 220M198 222H226"/>
  </g>
</svg>
"""


def draw(svg, size=1024):
    picture = GdkPixbuf.Pixbuf.new_from_file_at_size(str(svg), size, size)
    return Image.frombytes("RGBA", (picture.get_width(), picture.get_height()), picture.get_pixels(),
                           "raw", "RGBA", picture.get_rowstride())


def app_icon(size=1024):
    emblem = Image.open(HERE / "highNativeLeafEmblem.png").convert("RGBA").resize((size, size), Image.LANCZOS)
    corners = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(corners).rounded_rectangle((0, 0, size * 4 - 1, size * 4 - 1), radius=size * 4 // 5, fill=255)
    emblem.putalpha(corners.resize((size, size), Image.LANCZOS))
    return emblem


def save(name, image):
    image.resize((256, 256), Image.LANCZOS).save(OUT / f"{name}.png", optimize=True)
    image.save(OUT / f"{name}.ico", sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
    image.save(OUT / f"{name}.icns")


def main():
    OUT.mkdir(exist_ok=True)
    plain = (HERE / "high-native-file.svg").read_text(encoding="utf-8")
    (OUT / "file.svg").write_text(plain, encoding="utf-8")
    (OUT / "program.svg").write_text(plain.replace("</svg>", PROMPT.rstrip("\n")), encoding="utf-8")
    (OUT / "website.svg").write_text(plain.replace("</svg>", GLOBE.rstrip("\n")), encoding="utf-8")
    save("app", app_icon())
    for name in ("file", "program", "website"):
        save(name, draw(OUT / f"{name}.svg"))


if __name__ == "__main__":
    main()
