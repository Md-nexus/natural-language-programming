# High Native reference

Every built-in action. New to the language? Start with [LEARN.md](LEARN.md). `[x]` marks an optional input, and the first input may be written without its name. Exact rules are in [RULEBOOK.md](RULEBOOK.md).

### Screen and keyboard (command line)

- `show(value)`
- `ask(question, [at_least], [at_most])` text (limits are lengths)
- `ask_secret(question, [at_least], [at_most])`
- `ask_number(question, [at_least], [at_most])`
- `ask_whole_number(question, [at_least], [at_most])`
- `ask_choice(question, from)` one item of a list or key of a map
- `confirm(question)` yes/no
- `end_program()`

### Lists, maps, sets

- `add(value, to)`
- `remove(value, from)`
- `count(value)`
- `sort_a_to_z(list)`
- `sort_z_to_a(list)`
- `sort_low_to_high(list)`
- `sort_high_to_low(list)` (these four change the list)
- `reverse(items)` (changes it)
- `insert_item(items, place, item)`
- `remove_at(items, place)` gives the removed item
- `unique_items(items)`
- `copy_of(value)`
- `numbers(from, to)`
- `part_of(value, from, to)` both ends included
- `position_of(item, in)` or `nothing`
- `count_of(item, in)`
- `keys_of(map)`
- `values_of(map)`
- `merge_maps(first, with)`
- `pair_up(first, with)`
- `sum_of(items)`
- `largest(items)`
- `smallest(items)`

### With actions

- `change_each(items, with)`
- `keep_only(items, where)`
- `find_first(items, where)`
- `combine(items, with, [start])`
- `sort_by(items, by)` gives a new list
- `first_items(items, count)`

### Sets and fixed groups

- `unique_set([items])`
- `fixed_group(items)` cannot change
- `items_in_both(first, second)`
- `items_in_either(first, second)`
- `items_only_in(first, without)`

### Text

- `lowercase(text)`
- `uppercase(text)`
- `capitalise(text)`
- `trim_spaces(text)`
- `count_characters(text)`
- `split_text(text, by)`
- `join_text(items, by)`
- `replace_text(text, find, with)`
- `starts_with(text, start)`
- `ends_with(text, end)`
- `lines_of(text)`
- `pad_text(text, to)`
- `format_number(number, places)`
- `to_text(value)`
- `to_number(text)`
- `is_number(text)`
- `find_pattern(text, pattern)`
- `has_pattern(text, pattern)`
- `replace_pattern(text, pattern, with)` (Python patterns)

### Maths and chance

- `remainder(number, by)`
- `whole_divide(number, by)`
- `round_number(number, [places])`
- `round_down(number)`
- `round_up(number)`
- `absolute(number)`
- `square_root(number)`
- `power(number, to)`
- `logarithm(number, [base])`
- `sine(degrees)`
- `cosine(degrees)`
- `tangent(degrees)`
- `pi()`
- `bits_and(number, with)`
- `bits_or(number, with)`
- `bits_one_only(number, with)`
- `shift_left(number, by)`
- `shift_right(number, by)`
- `random_number(from, to)`
- `random_choice(from)`
- `make_currency(letters)` (then write `KSh500`)

### Passwords

- `protect(password)` gives a form safe to store
- `matches(password, against)`

### Files (inside the program's folder; writing only .txt .csv .json .md .log)

- `read_file(name)`
- `write_file(name, text)`
- `add_to_file(name, text)`
- `read_csv(name)`
- `write_csv(name, rows)`
- `file_exists(name)`
- `delete_file(name)`
- `make_folder(name)`
- `list_files([inside])`

### Data and the outside world

- `to_json(value)`
- `from_json(text)`
- `get_web(address, [headers])`
- `send_web(address, data, [headers])`
- `run_sql(file, command, [values])` SQLite; `file` ends in `.db`; write `?` for values; gives a list of maps
- `run_program(name, [inputs])`
- `program_inputs()`
- `environment_value(name)`

### Time, problems, tests

- `date(text)`
- `time_in(zone)` such as `"Africa/Lagos"`
- `make_time(text, [zone])`
- `in_zone(time, zone)`
- `wait(seconds)`
- `fail(message, [kind])`
- `problem_message()`
- `problem_kind()`
- `check_that(condition, [message])`

Under `--test`, the program runs until its first question, then the tests run. A test that asks a question fails.

To run slow lines at the same time: `together { set a = get_web(x); set b = get_web(y); }` (only `set name = ...;` lines inside).

### Python's library

- `use_python(name, [inputs])` calls anything Python can import, without writing Python: `set n = use_python("math.gcd", inputs: [12, 18]);`.

### Signs on your own things

Give a thing actions named `plus`, `minus`, `times`, `divide`, `equals` or `less_than`, each taking the other value. The thing goes on the left of the sign.

### Desktop windows and games

These need tkinter (on Ubuntu: `sudo apt install python3-tk`). Call `window_show()` last.

- `window_open(title, [width], [height])`, `window_show()`, `window_close()`
- `window_label(text)`, `window_button(label, does)`, `window_box(label)`, `window_value(box)`, `window_set(part, text)`
- `window_circle(x, y, radius, [colour])`, `window_rectangle(x, y, width, height, [colour])`, `window_line(x, y, to_x, to_y, [colour])`, `window_text(text, x, y, [colour])`, `window_clear()`
- `window_on_key(does)`, `window_on_click(does)`, `window_every(seconds, does)`

### Accounts, email and effects

- `sign_up(name, password)` makes an account and signs in; it gives `no` if the name is taken. `sign_in(name, password)` gives yes or no. `sign_out()`. These three work inside a button.
- `change_password(old, new_password)` and `delete_account(password)` act on the signed-in account and give yes or no.
- `send_reset_code(name)` emails a code when the account's name is an email address. `reset_password(name, code, new_password)` gives yes or no. A code works for 30 minutes and five tries.
- While signed in, `keep_for_visitor` values belong to the account. Signing out clears them from the browser.
- As the owner: `python3 -m highnative --accounts program.hn list` (or `reset NAME`, `delete NAME`).
- `signed_in_name()` gives the name, or `nothing`. Check it before showing anything private.
- `send_email(to, subject: "Hi", text: "Hello")` needs the computer to have `HN_EMAIL_SERVER` (such as `smtp.example.com:587`) and `HN_EMAIL_FROM`, plus `HN_EMAIL_USER` and `HN_EMAIL_PASSWORD` if the provider asks. At most 100 an hour. On a website it sends in the background: a failure shows in the terminal, and `try` can't catch it.

`icon:` on a link is "home", "car", "palette", "pin" or "arrow"; `as_button: yes` makes it look like a button. `top_menu` is a bar, and a `strong_text` first inside it sits at the left as the site name.

### 3D

`box_shape(x, y: 0, z: 0, width: 2, height: 1, depth: 1, colour: "red")` and `wheel_shape(x, y: 0, z: 0, radius: 1, width: 0.5)` make shapes (y is up). `show_3d(shapes, description: "A car", on_scroll: yes)` draws them: drag or arrow keys spin, and `on_scroll` assembles them in list order as the page scrolls. Put it in the first of two `columns` to keep it on the left. See examples/car.hn.

`colour_grid({"Red": "#c00"}, chosen: "Red")` shows colour squares and gives the name just clicked, or `nothing`. `curve_shape([[x, bottom, top, half_width], ...], colour: "red")` makes a smooth body. `box_shape` takes `glows: yes`; `wheel_shape` takes `spokes: 5`.

`curve_shape` also takes a fifth number in each slice (half width at the top), `finish:` "paint", "glass", "matte" or "metal", and `arches: [[x, y, radius]]` to cut wheel openings. `show_3d(shapes, description: "A car", look: "blueprint", behind_page: yes, on_scroll: yes)` draws line art behind the whole page that comes together as you scroll; give each `section` after it a little text, as each takes most of a screen. On narrow screens the links in a `top_menu` fold behind a menu button.

### Payments and other websites

- `start_payment(amount, currency: "NGN", email: address)` sends the visitor to pay, then back to the same page with `?reference=...`.
- `take_payment(reference)` gives the amount paid, one time only, or `nothing`. Both work inside a button.
- `address_value(name)` gives the value of `?name=` in the page's address, or `nothing`.
- `go_to_website(address)` sends the visitor to an https address. It works inside a button.
- In a `style` block, `appear: "fade";` (or `"rise"`, `"zoom"`) animates things as a page opens.
- Clicking a button updates the page without reloading it, unless you add your own JavaScript.

### Your own Python

- `use_file("sums.py");` at the top makes its functions actions. This reaches any Python library.

## Websites

```hn
theme("forest");                         // plain, forest, ocean, sunset, night
keep guests = [];                        // shared by all visitors
keep_for_visitor basket = [];            // one per browser

page home {                              // a website needs "home"
    page_title("Cafe");
    top_menu { link("Home", to: home); link("Tea", to: item("Tea")); }
    heading("Cafe");
    columns {
        card { subheading("Menu"); bullet_list(["Tea", "Coffee"]); }
        card {
            set who = text_box("Your name", at_most: 40);
            button("Sign") { add(who, to: guests); show("Thank you {who}"); }
        }
    }
    section guest_book {
        for_each guest in guests { show(guest); }
    }
}

page item using (title) {                // value comes from the address: check it
    heading(title);
    button("Add to basket") { add(title, to: basket); go_to(home); }
}

style heading { colour: "darkgreen"; place: "centre"; }
style button pointed_at { background: "black"; }
```

How pages run:

- A page runs from the top on every visit and every click. A box line gives what the visitor typed (or its starting value). Code above a button runs before the button's block.
- A button's block runs only for the click. `show` inside it appears under that button; after `go_to`, at the top of the new page. After a click the boxes start fresh, so store what matters with `keep` or `keep_for_visitor`.
- Names set in a page belong to that page.
- Every required box on a page must be filled before any button works. Use `optional: yes`, or put separate forms in `form_area { }`.
- Buttons cannot be inside buttons. `go_to` works only inside a button.
- `link(to:)` takes a page name (no quotes), a section name, `page("value")`, or text starting `http://`, `https://`, `mailto:` or `tel:`.

**Blocks:** `section name { }`
- `columns { }`
- `card { }`
- `top_menu { }`
- `header { }`
- `footer { }`
- `sidebar { }`
- `main_area { }`
- `article_area { }`
- `search_area { }`
- `address_area { }`
- `sentence { }` (parts on one line)
- `form_area { }`
- `fold_out(title) { }`
- `popup(label) { }`
- `tabs { tab("One") { } tab("Two") { } }`
- `drawing(300, height: 200) { }`

### Text

- `heading(text)`
- `subheading(text)`
- `small_heading(text)`
- `show(value)`
- `strong_text(text)`
- `italic_text(text)`
- `small_text(text)`
- `highlighted_text(text)`
- `underlined_text(text)`
- `deleted_text(text)`
- `inserted_text(text)`
- `superscript_text(text)`
- `subscript_text(text)`
- `keyboard_text(text)`
- `code_block(text)`
- `quote(text, [by])`
- `abbreviation(short, meaning)`
- `time_text(value)`
- `line_break()`
- `divider()`
- `progress_bar(value, out_of)`
- `meter(value, out_of)`

### Lists and tables

- `bullet_list(items)`
- `numbered_list(items)`
- `definition_list(items)` (a map)
- `check_list(label, from)` gives the ticked list
- `table(rows, [headings], [caption], [totals], [row_headings])`
- `wide_cell(text, [across], [down])` used as a cell

### Pictures and media (files kept next to the program)

- `picture(file, description, [to], [caption], [small])`
- `video(file, description, [loop], [autoplay], [muted], [subtitles], [cover])`
- `audio(file, description, [loop], [autoplay])`
- `embed(address, title)` https only
- `download_link(text, file)`
- `link(text, to, [new_tab], [icon], [as_button])`

### Boxes (`set x = ...`):

- `text_box(label, [optional], [suggestions], [start], [off], [locked], [at_most])`
- `long_text_box(label, [optional], [start], [off], [locked], [at_most])`
- `number_box(label, [at_least], [at_most], [optional], [start], [off], [locked])`
- `email_box(label, [optional], [start], [off], [locked])`
- `password_box(label, [optional])`
- `date_box(label, [optional], [start], [off], [locked])` gives a date
- `time_box(label, [optional], [start], [off], [locked])`
- `month_box(label, [optional], [start], [off], [locked])`
- `week_box(label, [optional], [start], [off], [locked])`
- `web_address_box(label, [optional], [start], [off], [locked])`
- `phone_box(label, [optional], [start], [off], [locked])`
- `search_box(label, [optional], [start], [off], [locked])`
- `colour_box(label)`
- `slider(label, from, to)`
- `drop_down(label, from, [start], [off])` (a map of lists makes groups)
- `radio_buttons(label, from, [start], [off])`
- `checkbox(label, [start], [off])` gives yes/no
- `file_box(label, [optional])` gives the saved name or `nothing`
- `files_box(label, [optional])` gives a list
- `hidden_box(value)` visitors can change it

### Buttons

- `button(label) { }`
- `reset_button(label)`
- `off_button(label)`
- `go_to(to)`

### Page settings

- `theme(name)`
- `page_title(text)`
- `page_description(text)`
- `page_language(code)`
- `page_direction(direction)` `"right_to_left"` or `"left_to_right"`
- `page_icon(file)`
- `page_picture(file, website)`
- `hide_from_search()`

### Inside `drawing`

- `draw_circle(x, y, radius, [colour])`
- `draw_rectangle(x, y, width, height, [colour])`
- `draw_line(x, y, to_x, to_y, [colour])`
- `draw_text(text, x, y, [colour])`

**Styles** (top of the file, websites only): `style target { name: "value"; }` or `style target state { }`. Targets: `page heading subheading small_heading text strong_text small_text link picture button card columns top_menu header footer sidebar main_area article_area search_area address_area sentence tabs popup message table cell table_heading list quote code_block form_box label divider drawing video`, a section name or a `style_name`; also `style link in footer { }`. States: `pointed_at chosen pressed on_phones on_tablets in_dark_mode switched_off ticked placeholder selected_text invalid first last every_other before after held_sideways held_upright in_narrow_space`. `content` goes with `before`/`after`; also `font_file`, `most_lines`, and `url(file)` for pictures next to the program; movement steps `start`, `at_1` to `at_99`, `halfway`, `end`. Short cuts: `gradient shadow shape frosted smooth` ([STYLING.md](STYLING.md)). Names: `colour background_colour space_inside space_around place` (left/centre/right) `size` (tiny small medium large huge or a number) `bold rounded font` (plain serif typewriter), and any CSS property with underscores (`border_radius`).

### Your own front-end files

- `use_file("style.css");`, `use_file("effects.js");`, `use_file("part.html");`. Use these for animation or anything High Native lacks. Give your own HTML buttons `type="button"`.

