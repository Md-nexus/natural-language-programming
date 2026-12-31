# Styling

```
style heading {
    colour: "dark green";
    size: "huge";
    place: "centre";
}
style button pointed_at { background: "orange"; }
style columns on_phones { display: "block"; }
```

`style`, then what it is for, then optionally when. Styles go in the program you run, outside any page, and apply to the whole website. Try `examples/styled.hn`.

A `top_menu` folds its links behind a menu button on narrow screens by itself.

**What:** page, heading, subheading, small_heading, text, strong_text, small_text, link, picture, video, drawing, button, card, columns, top_menu, header, footer, sidebar, sentence, tabs, popup, message, table, cell, table_heading, list, quote, code_block, form_box, label, divider, or the name of one of your sections.

**When:** `pointed_at` (the mouse is over it), `chosen` (reached with the keyboard), `pressed` (while it is held down), `on_phones` (narrow screens), `on_tablets` (middle-sized screens), `in_dark_mode` (the visitor's device is set to dark), `switched_off` (an `off_button` or a box with `off: yes`), `ticked` (a ticked box), `placeholder` (the grey hint inside an empty box), `selected_text` (text the visitor has highlighted), `invalid` (a box filled in wrongly), `first`, `last`, `every_other` (by place among its neighbours), `before`, `after` (something added in front or behind), `held_sideways`, `held_upright` (how the screen is turned), `in_narrow_space` (the box around it is 400 pixels wide or less).

| Everyday style | Values |
| --- | --- |
| `colour` or `color`, `background` | A colour name ("dark green") or code ("#009E73") |
| `size` | tiny, small, medium, large, huge, or a number |
| `place` | left, centre, right |
| `bold`, `rounded` | "yes" or "no", in quotation marks; rounded also takes "a little", "a lot" or a number |
| `font` | plain, serif, typewriter, or a font name |
| `space_inside`, `space_around` | A number, or CSS such as "8px 16px" |

## Short cuts

| Style | Values |
| --- | --- |
| `gradient` | Colours joined by "to", from top to bottom: "orange to pink" |
| `shadow` | small, medium, large or no |
| `shape` | circle, triangle, diamond or hexagon |
| `frosted` | "yes" blurs what is behind; give it a see-through background such as "#fff8" |
| `smooth` | "yes" makes changes glide, such as on `pointed_at` |
| `size` on text | "18 to 40" grows with the screen |

```
style card { gradient: "orange to pink"; shadow: "medium"; smooth: "yes"; }
style card pointed_at { shadow: "large"; translate: "0 -4px"; }
```

## Any CSS

**Everything else in CSS** works by writing its name with underscores: `box_shadow`, `letter_spacing`, `grid_template_columns`. A number without a unit means pixels. A name I don't know gives a warning.

A page's `colour` and `background_colour` are also used by cards, messages and the top menu, so text stays readable on a dark page.

## Added content, narrow boxes and your own files

```
style link before { content: "-> "; }

style card { container_type: "inline-size"; }
style text in card in_narrow_space { size: "small"; }

style heading { font: "Lobster"; font_file: "lobster.woff2"; }
style card { background_image: "url(leaf.png)"; most_lines: 3; }
```

- `content` only goes with `before` or `after`.
- `in_narrow_space` needs a box around it with `container_type: "inline-size"`.
- Pictures and fonts (woff, woff2, ttf, otf) must be next to your program or in a folder inside it.
- `most_lines` cuts longer text off after that many lines.

## One single item

Give it a `style_name`, then style that name.

```
style buy { background: "orange"; }

page home {
    button("Buy now", style_name: "buy") { show("Thank you!"); }
}
```

A `style_name` is one word in small letters. It works on buttons and on anything written like an action, such as `heading`, `show` and `picture`. The same name on several things styles them all.

## One thing inside another

```
style link in footer { colour: "grey"; }
```

The outer one can be a part, a section or a `style_name`.

## Movements

```
movement wiggle {
    start { rotate: "0deg"; }
    halfway { rotate: "5deg"; }
    end { rotate: "0deg"; }
}

style picture pointed_at { move: "wiggle"; lasting: 2; repeating: "yes"; }
```

Between `start` and `end` you can also use `at_25`, `at_80` and so on, up to `at_99`. `lasting` is in seconds (1 if you leave it out). `repeating` is "no" unless you say "yes". Visitors whose device asks for less movement see none. For a single entrance, `appear: "fade"`, `"rise"` or `"zoom"` still works.

## What CSS is covered

| Area | How |
| --- | --- |
| Box sizes, spacing, borders | `space_inside`, `space_around`, `rounded`; `width`, `max_width`, `border`, `box_sizing` |
| Flexbox | `columns`, or `display: "flex"` with `flex_direction`, `flex_wrap`, `justify_content`, `align_items`, `gap`, `flex_grow` |
| Grid | `display: "grid"` with `grid_template_columns`, `grid_template_areas`, `grid_column`, `grid_row` |
| Position and layers | `position` (also "sticky"), `top`, `left`, `inset`, `z_index` |
| Added content and picking | `before`, `after`, `first`, `last`, `every_other` |
| Text | `most_lines`, `font_file`, `font`, `size`, `bold`, `line_height`, `letter_spacing`, `text_shadow`, `text_overflow` |
| Colour and backgrounds | `colour`, `background`, `gradient`, `background_image`, `shape`, `clip_path` |
| Effects | `shadow`, `frosted`, `filter`, `backdrop_filter`, `mix_blend_mode`, `opacity` |
| Transforms and motion | `rotate`, `scale`, `translate`, `transform`, `perspective`, `smooth`, `transition`, `movement`, `appear` |
| Forms and scrolling | The "when" words above; `accent_color`, `cursor`, `scroll_snap_type`, `scroll_behavior` |
| Screen sizes | `on_phones`, `on_tablets`, `held_sideways`, `held_upright`, `in_narrow_space`, "18 to 40", or CSS such as `width: "clamp(200px, 50vw, 600px)"` |

Anything else, such as a different narrow-box width or other patterns for picking items, goes in your own file with `use_file("style.css");`.
