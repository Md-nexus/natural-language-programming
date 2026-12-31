"""style blocks."""

import unittest
from pathlib import Path

import test_websites


class Styles(unittest.TestCase):
    setUp = test_websites.Websites.setUp
    write = test_websites.Websites.write
    start = test_websites.Websites.start
    new_browser = test_websites.Websites.new_browser
    get = test_websites.Websites.get
    check = test_websites.Websites.check

    def test_styles(self):
        self.start('''style heading { colour: "dark green"; size: "huge"; place: "centre"; }
        style button pointed_at { background: "orange"; }
        style button { place: "right"; rounded: "a lot"; }
        style columns on_phones { display: "block"; }
        style news { space_inside: 12; letter_spacing: "1px"; }
        page home { heading("Hi"); section news { show("x"); } button("Go") { show("y"); } }''')
        page = self.get()
        for piece in ("h1 { color: darkgreen; font-size: 2.5rem; text-align: center; }", "button:hover { background: orange; }",
                      "p:has(> button), div:has(> button) { text-align: right; }", "border-radius: 999px",
                      "@media (max-width: 600px)", "#news { padding: 12px; letter-spacing: 1px; }"):
            self.assertIn(piece, page)

    def test_style_mistakes(self):
        found = self.check('style headin { colour: "red"; } style text { colur: "red"; place: "middle"; } page home { show("x"); }')
        for piece in ("headin", "heading", "colour", "centre"):
            self.assertIn(piece, found)

    def test_one_item_nesting_conditions_and_movements(self):
        self.start('''style buy { background: "orange"; }
        style photo { size: "small"; }
        style link in footer { colour: "grey"; }
        style page in_dark_mode { background: "black"; colour: "white"; }
        style columns on_tablets { gap: 8; }
        style button pressed { size: "small"; }
        movement wiggle { start { rotate: "0deg"; } halfway { rotate: 5; } end { rotate: "0deg"; } }
        style buy pointed_at { move: "wiggle"; lasting: 2; repeating: "yes"; }
        page home {
            heading("Hi", style_name: "title");
            show("Price", style_name: "price");
            link("Home", to: home, as_button: yes, style_name: "back");
            button("Buy now", style_name: "buy") { show("Sold"); }
            footer { link("Top", to: home); }
        }
        style title { colour: "red"; } style price { bold: "yes"; } style back { rounded: "no"; }
        style photo { colour: "red"; }
        page more { heading("x", style_name: "photo"); }''')
        page = self.get()
        for piece in ('<h1 class="sn-title">Hi</h1>', '<p class="sn-price">Price</p>', 'class="sn-back as_button"',
                      '<button class="sn-buy" name="button"', ".sn-buy { background: orange; }", "footer a, .footer a" if False else ".footer a { color: grey; }",
                      "@media (prefers-color-scheme: dark)", "--page: black", "(max-width: 1024px)", "button:active",
                      "@keyframes hnm_wiggle", "50% { rotate: 5deg; }", ".sn-buy:hover { animation: hnm_wiggle 2s ease infinite; }",
                      "prefers-reduced-motion"):
            self.assertIn(piece, page)

    def test_new_style_mistakes(self):
        found = self.check('''movement spin { middle { rotate: 1; } }
        style card { move: "spni"; }
        style text { lasting: 2; }
        page home { heading("x", style_name: "button"); heading("y", style_name: "Bad Name"); }''')
        for piece in ("start, halfway, end", "no movement called", "go with", "already means", "one word"):
            self.assertIn(piece, found)

    def test_helpers_states_and_bare_numbers(self):
        self.start('''style card { gradient: "orange to dark green"; shadow: "large"; frosted: "yes"; smooth: "yes"; }
        style picture { shape: "hexagon"; aspect_ratio: 2; }
        style heading { size: "18 to 40"; margin_top: "-8"; }
        style sidebar { flex_grow: 1; flex_shrink: 0; grid_column: 2; mix_blend_mode: "multiply"; }
        style form_box placeholder { colour: "dark grey"; }
        style page selected_text { background: "yellow"; }
        style button switched_off { opacity: 0.5; }
        style form_box ticked { accent_color: "dark green"; }
        page home { heading("Hi"); }''')
        page = self.get()
        for piece in ("linear-gradient(orange, darkgreen)", "box-shadow: 0 12px 32px #0004", "backdrop-filter: blur(10px)",
                      "transition: all 0.25s ease", "clip-path: polygon(25% 0", "aspect-ratio: 2;",
                      "clamp(18px, 0.5rem + 3vw, 40px)", "margin-top: -8px", "flex-grow: 1; flex-shrink: 0; grid-column: 2;",
                      "input::placeholder, textarea::placeholder, select::placeholder { color: darkgrey; }",
                      "::selection { background: yellow; }", "button:disabled", "input:checked", "accent-color: darkgreen"):
            self.assertIn(piece, page)
        self.assertNotIn("body::selection", page)

    def test_helper_mistakes(self):
        found = self.check('''style card { gradient: "orange"; shadow: "big"; shape: "cirle"; frosted: "maybe"; }
        style picture { size: "10 to 20"; }
        page home { show("x"); }''')
        for piece in ("joined by", "shadow is", "circle", "frosted is", "size is"):
            self.assertIn(piece, found)

    def test_added_content_picking_and_your_own_files(self):
        (Path(self.folder.name) / "my leaf.png").write_bytes(b"picture")
        (Path(self.folder.name) / "mine.woff2").write_bytes(b"font")
        self.start("""style page { scroll_behavior: "smooth"; }
        style heading { font: "Mine"; font_file: "mine.woff2"; }
        style link before { content: "say 'hi'"; }
        style divider after { }
        style card { background_image: "url(my leaf.png)"; container_type: "inline-size"; }
        style text in card in_narrow_space { colour: "red"; }
        style text every_other { colour: "green"; }
        style button first { colour: "red"; }
        style picture held_sideways { width: "50%"; }
        style text { most_lines: 2; transition_duration: 1; }
        movement slide { start { opacity: 0; } at_25 { opacity: 1; } end { opacity: 0; } }
        page home { heading("x"); }""")
        page = self.get()
        for piece in ('@font-face { font-family: Mine; src: url("/files/mine.woff2")', 'html { scroll-behavior: smooth; }',
                      "content: \"say 'hi'\"", '::after { content: ""; }', 'url("/pictures/my%20leaf.png")',
                      "@container (max-width: 400px)", ":nth-child(even)", ":first-child", "(orientation: landscape)",
                      "-webkit-line-clamp: 2", "transition-duration: 1s", "25% { opacity: 1; }"):
            self.assertIn(piece, page)
        for address in ("/files/mine.woff2", "/pictures/my%20leaf.png"):
            self.assertEqual(self.new_browser().open(self.base + address).status, 200, address)

    def test_added_content_and_file_mistakes(self):
        found = self.check("""style card { content: "x"; }
        style heading { font_file: "gone.woff2"; }
        style button { most_lines: "two"; background_image: "url(gone.png)"; }
        style text in card in_narrow_space { colour: "red"; }
        page home { show("x"); }""")
        for piece in ("goes with", "Name the font", "whole number", "gone.png", "container_type"):
            self.assertIn(piece, found)
        self.assertIn("Line 4:", found)


if __name__ == "__main__":
    unittest.main()
