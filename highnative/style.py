"""style blocks: everyday words, and any CSS written with underscores, turned into CSS."""

import re

from .errors import did_you_mean

# name used in High Native -> what it means on the page
TARGETS = {
    "page": "body", "heading": "h1", "subheading": "h2", "small_heading": "h3", "text": "p",
    "strong_text": "strong", "small_text": "small", "link": "a", "picture": "img", "button": "button",
    "card": ".card", "columns": ".columns", "top_menu": ".top_menu", "header": ".header",
    "footer": ".footer", "sidebar": ".sidebar", "article_area": ".article_area", "main_area": ".main_area", "search_area": ".search_area", "address_area": ".address_area", "sentence": ".sentence", "tabs": ".tabs",
    "popup": "[popover]", "message": ".message", "table": "table", "cell": "td", "table_heading": "th",
    "list": "ul, ol", "quote": "blockquote", "code_block": "pre", "form_box": "input, textarea, select",
    "label": "label", "divider": "hr", "drawing": "svg", "video": "video",
}
WHEN = {"pointed_at": ("", ":hover"), "chosen": ("", ":focus-visible"),
        "on_phones": ("@media (max-width: 600px)", ""),
        "on_tablets": ("@media (min-width: 601px) and (max-width: 1024px)", ""),
        "in_dark_mode": ("@media (prefers-color-scheme: dark)", ""), "pressed": ("", ":active"),
        "switched_off": ("", ":disabled"), "ticked": ("", ":checked"),
        "placeholder": ("", "::placeholder"), "selected_text": ("", "::selection"),
        "before": ("", "::before"), "after": ("", "::after"), "invalid": ("", ":user-invalid"),
        "first": ("", ":first-child"), "last": ("", ":last-child"), "every_other": ("", ":nth-child(even)"),
        "held_sideways": ("@media (orientation: landscape)", ""),
        "held_upright": ("@media (orientation: portrait)", ""),
        "in_narrow_space": ("@container (max-width: 400px)", "")}
TEXT_SIZES = {"tiny": "0.7rem", "small": "0.85rem", "medium": "1rem", "large": "1.5rem", "huge": "2.5rem"}
BOX_SIZES = {"tiny": "15%", "small": "30%", "medium": "50%", "large": "75%", "huge": "100%"}
BOXES = {"picture", "video", "drawing", "table"}
EVERYDAY = {"colour": "color", "color": "color", "background_colour": "background", "space_inside": "padding",
            "space_around": "margin", "background_color": "background"}
ROUNDED = {"yes": "10px", "no": "0", "a little": "4px", "a lot": "999px"}
FONTS = {"plain": "system-ui, sans-serif", "serif": "Georgia, serif", "typewriter": "ui-monospace, monospace"}
SHADOWS = {"no": "none", "small": "0 1px 3px #0003", "medium": "0 4px 12px #0003", "large": "0 12px 32px #0004"}
SHAPES = {"circle": "circle(50%)", "triangle": "polygon(50% 0, 100% 100%, 0 100%)",
          "diamond": "polygon(50% 0, 100% 50%, 50% 100%, 0 50%)",
          "hexagon": "polygon(25% 0, 75% 0, 100% 50%, 75% 100%, 25% 100%, 0 50%)"}
# CSS where a bare number is not a length, so no px is added.
UNITLESS = set("""scale opacity z-index order line-height font-weight flex flex-grow flex-shrink column-count
aspect-ratio grid-area grid-column grid-row grid-column-start grid-column-end grid-row-start grid-row-end
animation-iteration-count zoom tab-size -webkit-line-clamp""".split())
# CSS where a bare number is a time.
SECONDS = {"animation-delay", "animation-duration", "transition-delay", "transition-duration"}
# These act on the whole window, which CSS reads from html rather than body.
WINDOW = ("scroll-behavior:", "scroll-snap-type:", "scroll-padding")
# Other CSS names that are accepted without a warning.
CSS = """align-content align-items align-self animation aspect-ratio backdrop-filter background-image
background-position background-repeat background-size border border-bottom border-collapse border-color
border-left border-radius border-right border-style border-top border-width bottom box-shadow box-sizing
clip-path column-count column-gap cursor direction display filter flex flex-basis flex-direction flex-grow
flex-shrink flex-wrap float font-family font-size font-style font-variant font-weight gap grid-area
grid-column grid-row grid-template-areas grid-template-columns grid-template-rows height justify-content
justify-items left letter-spacing line-height list-style margin-bottom margin-left margin-right margin-top
max-height max-width min-height min-width object-fit opacity order outline overflow overflow-x overflow-y
padding-bottom padding-left padding-right padding-top place-items position right row-gap scroll-behavior
text-align text-decoration text-indent text-overflow text-shadow text-transform top transform transition
rotate scale translate vertical-align visibility white-space width word-spacing z-index
accent-color animation-delay animation-direction animation-duration animation-fill-mode animation-iteration-count
animation-name animation-timeline animation-timing-function appearance backface-visibility background-attachment
background-blend-mode background-clip background-origin border-image border-spacing border-top-left-radius
border-top-right-radius border-bottom-left-radius border-bottom-right-radius caret-color column-span contain
container container-name container-type content-visibility flex-flow font-stretch grid grid-auto-columns
grid-auto-flow grid-auto-rows grid-column-start grid-column-end grid-row-start grid-row-end grid-template
hyphens inline-size block-size inset isolation justify-self list-style-type margin-block margin-inline
mask-image mix-blend-mode object-position outline-offset overflow-wrap overscroll-behavior padding-block
padding-inline perspective perspective-origin place-content place-self pointer-events resize scroll-margin
scroll-padding scroll-snap-align scroll-snap-type tab-size table-layout text-decoration-color
text-underline-offset text-wrap touch-action transform-origin transform-style transition-delay
transition-duration transition-property transition-timing-function user-select will-change word-break
zoom content""".split()


STEPS = {"start": "0%", "halfway": "50%", "end": "100%"}


def selector(target, sections, names=()):
    """The CSS selector for what is being styled, or None."""
    if target in TARGETS:
        return TARGETS[target]
    if target in names:
        return f".sn-{target}"
    return f"#{target}" if target in sections else None


def _colour(value):
    """"dark green" is darkgreen in CSS."""
    return re.sub(r"^(dark|light) (\w+)$", r"\1\2", value)


def _each(selectors, form):
    return ", ".join(form.format(s.strip()) for s in selectors.split(","))


def movement(name, steps, complain, warn):
    """movement wiggle { start { } halfway { } end { } } as CSS keyframes."""
    frames = []
    for token, lines in steps:
        between = re.fullmatch(r"at_(\d{1,2})", str(token))
        if str(token) not in STEPS and not between:
            complain(token, f'A movement has these steps: {", ".join(STEPS)}, or at_25 for a quarter of the way '
                            '(any number up to 99).', did_you_mean(str(token), list(STEPS)))
            continue
        if any(line[1] in ("move", "lasting", "repeating", "appear", "place") for line in lines):
            complain(token, "A step only says how the thing looks at that moment.")
            continue
        css = rules("card", None, lines, {}, complain, warn)
        body = css[css.index("{") + 1:css.rindex("}")] if css else ""
        frames.append(f"{int(between[1])}%" + f" {{{body}}}" if between else f"{STEPS[str(token)]} {{{body}}}")
    return f"@keyframes hnm_{name} {{ {' '.join(frames)} }}"


def rules(target, when, lines, sections, complain, warn, outer=None, names=(), movements=(), file_address=None):
    """lines: (token, name, value). Returns the CSS for one style block."""
    bases = []
    for wanted in [target] if outer is None else [outer, target]:
        found = selector(str(wanted), sections, names)
        if found is None:
            known = list(TARGETS) + list(sections) + list(names)
            complain(wanted, f'I don\'t know how to style "{wanted}".', did_you_mean(str(wanted), known))
            return ""
        bases.append(found)
    base = bases[-1]
    if outer is not None:
        base = ", ".join(f"{o.strip()} {i.strip()}" for o in bases[0].split(",") for i in bases[1].split(","))
    # A name on pictures, videos, drawings or tables is sized as a box, like they are.
    kinds = names.get(str(target), set()) if isinstance(names, dict) else set()
    boxed = str(target) in BOXES or bool(kinds) and kinds <= BOXES | {"table", "drawing"}
    clickable = str(target) in ("button", "link") or bool(kinds) and kinds <= {"button", "link"}
    media, state = "", ""
    if when is not None:
        if str(when) not in WHEN:
            complain(when, f'After "{target}", write one of: {", ".join(WHEN)}.')
            return ""
        media, state = WHEN[str(when)]
        if str(when) == "selected_text" and str(target) == "page" and outer is None:
            base = ""                                       # selected text anywhere on the page
    main, extra = [], []
    moving, timing = None, {}
    added = state in ("::before", "::after")                # something put there by the style itself
    font_file, font = None, None
    for token, name, value in lines:
        if re.search(r"[{}<>;\\]", value):
            complain(token, "A style value can't contain { } < > ; or \\.")
            continue
        if file_address and "url(" in value:                # pictures of yours named in CSS
            value = re.sub(r"""url\(\s*['"]?(?![a-z]+:|//|#|/)([^'")]+?)['"]?\s*\)""",
                           lambda m: f'url("{file_address(token, m[1])}")', value)
        if name == "content":
            if not added:
                complain(token, '"content" goes with "before" or "after", such as: style link before { ... }')
                continue
            main.append(f"content: {value if value.startswith('url(') else chr(34) + value + chr(34)}")
        elif name == "font_file":
            font_file = (token, value)
        elif name == "most_lines":
            if not re.fullmatch(r"[1-9]\d*", value):
                complain(token, "most_lines is a whole number of lines, such as 2.")
                continue
            main.append(f"display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: {value}; overflow: hidden")
        elif name == "place":
            side = {"left": "left", "centre": "center", "center": "center", "right": "right"}.get(value)
            if side is None:
                complain(token, 'place is "left", "centre" or "right".')
                continue
            margins = {"left": "0 auto 0 0", "center": "0 auto", "right": "0 0 0 auto"}[side]
            if boxed:
                main.append(f"display: block; margin-inline: {'0 auto' if side == 'left' else 'auto 0' if side == 'right' else 'auto'}")
            elif clickable:
                around = "" if outer is None else f"{bases[0]} "
                extra.append((_each(bases[-1], around + "p:has(> {0}), " + around + "div:has(> {0})"), f"text-align: {side}"))
            else:
                main.append(f"text-align: {side}")
                if str(target) == "page":
                    main.append(f"margin: {margins}")
        elif name == "size":
            box = boxed
            fluid = re.fullmatch(r"(\d+) to (\d+)", value)
            if fluid and not box and int(fluid[1]) <= int(fluid[2]):     # grows with the screen
                main.append(f"font-size: clamp({fluid[1]}px, 0.5rem + 3vw, {fluid[2]}px)")
                continue
            sizes = BOX_SIZES if box else TEXT_SIZES
            if value not in sizes and not re.fullmatch(r"\d+(\.\d+)?", value):
                complain(token, f'size is {", ".join(sizes)}, or a number.' + ("" if box else ' Text can also grow with the screen: "18 to 40".'))
                continue
            main.append(f"{'width' if box else 'font-size'}: {sizes.get(value, value + 'px')}")
        elif name == "gradient":
            colours = [_colour(part.strip()) for part in value.split(" to ")]
            if len(colours) < 2 or not all(re.fullmatch(r"#[0-9a-fA-F]+|[a-zA-Z]+", c) for c in colours):
                complain(token, 'gradient is two or more colours joined by "to", such as "orange to pink".')
                continue
            main.append(f"background-image: linear-gradient({', '.join(colours)})")
        elif name == "shadow":
            if value not in SHADOWS:
                complain(token, 'shadow is "small", "medium", "large" or "no".')
                continue
            main.append(f"box-shadow: {SHADOWS[value]}")
        elif name == "shape":
            if value not in SHAPES:
                complain(token, f'shape is {", ".join(SHAPES)}.', did_you_mean(value, list(SHAPES)))
                continue
            main.append(f"clip-path: {SHAPES[value]}")
        elif name in ("frosted", "smooth"):
            if value not in ("yes", "no"):
                complain(token, f'{name} is "yes" or "no".')
                continue
            if name == "smooth":                            # changes glide instead of jumping
                main.append(f"transition: {'all 0.25s ease' if value == 'yes' else 'none'}")
            else:                                           # blurs what is behind
                blur = "blur(10px)" if value == "yes" else "none"
                main.append(f"-webkit-backdrop-filter: {blur}; backdrop-filter: {blur}")
        elif name == "appear":
            if value not in ("fade", "rise", "zoom"):
                complain(token, 'appear is "fade", "rise" or "zoom".')
                continue
            main.append(f"animation: hn_{value} 0.6s ease both")
        elif name == "move":
            if value not in movements:
                complain(token, f'There is no movement called "{value}".', did_you_mean(value, list(movements)))
                continue
            moving = (token, value, len(main))
        elif name in ("lasting", "repeating"):
            good = re.fullmatch(r"\d+(\.\d+)?", value) if name == "lasting" else value in ("yes", "no")
            if not good:
                complain(token, "lasting is a number of seconds." if name == "lasting" else 'repeating is "yes" or "no".')
                continue
            timing[name] = (token, value)
        elif name == "bold":
            main.append(f"font-weight: {'normal' if value == 'no' else 'bold'}")
        elif name == "rounded":
            main.append(f"border-radius: {ROUNDED.get(value, value + 'px' if value.isdigit() else value)}")
        elif name == "font":
            font = value
            main.append(f"font-family: {FONTS.get(value, value)}")
        else:
            prop = EVERYDAY.get(name, name.replace("_", "-"))
            if prop not in CSS and prop not in EVERYDAY.values() and not prop.startswith(("-webkit-", "-moz-")):
                warn(token, f'I don\'t know the style "{name}", so the browser may ignore it.',
                     did_you_mean(name, [c.replace("-", "_") for c in CSS] + list(EVERYDAY)
                                  + ["place", "size", "bold", "rounded", "font", "font_file", "most_lines", "gradient", "shadow", "shape", "frosted", "smooth"]))
            if prop == "color" or prop == "background" or prop.endswith("-color"):
                value = _colour(value)
            if prop == "rotate" and re.fullmatch(r"-?\d+(\.\d+)?", value):
                value += "deg"
            if re.fullmatch(r"-?\d+(\.\d+)?", value) and prop not in UNITLESS:
                value += "s" if prop in SECONDS else "px"
            main.append(f"{prop}: {value}")
    if moving:
        if any(part.startswith("animation:") for part in main):
            complain(moving[0], 'Use "appear" or "move", not both.')
        forever = " infinite" if timing.get("repeating", (None, "no"))[1] == "yes" else ""
        main.insert(moving[2], f"animation: hnm_{moving[1]} {timing.get('lasting', (None, '1'))[1]}s ease{forever}")
    else:
        for token, _ in timing.values():
            complain(token, '"lasting" and "repeating" go with "move".')
    if added and not any(part.startswith("content:") for part in main):
        main.insert(0, 'content: ""')                       # without this, CSS draws nothing
    css = []
    if font_file:
        token, name = font_file
        if font is None or not re.fullmatch(r"[\w -]+", font):
            complain(token, 'Name the font too, such as: font_file: "lobster.woff2"; font: "Lobster";')
        elif file_address:
            css.append(f'@font-face {{ font-family: {font}; src: url("{file_address(token, name)}"); font-display: swap; }}')
    if str(target) == "page" and outer is None and not state:
        window = [part for part in main if part.startswith(WINDOW)]
        main = [part for part in main if part not in window]
        if window:
            css.append(f"html {{ {'; '.join(window)}; }}")
    if main:
        css.append(f"{_each(base, '{0}' + state)} {{ {'; '.join(main)}; }}")
    css += [f"{where} {{ {what}; }}" for where, what in extra]
    if str(target) == "page" and outer is None and not state:      # cards, messages and bars follow the page's colours
        set_to = dict(part.split(": ", 1) for part in main)
        roles = [f"{role}: {set_to[prop]}" for prop, role in (("color", "--text"), ("background", "--page")) if prop in set_to]
        if roles:
            css.append(f":root {{ {'; '.join(roles)}; --card: color-mix(in srgb, var(--text) 8%, var(--page)); }}")
    faces = [part for part in css if part.startswith("@font-face")]     # fonts can't sit inside @media
    text = "\n".join(part for part in css if part not in faces)
    wrapped = f"{media} {{\n{text}\n}}" if media and text else text
    return "\n".join(faces + ([wrapped] if wrapped else []))
