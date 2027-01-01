# High Native: complete guide for AI models

You are reading everything needed to write High Native (`.hn`) programs. High Native is a small language that is translated to Python. It is new: do not guess syntax from other languages. If something is not in this file, it does not exist. The full file, with complete example programs, is https://highnative.pages.dev/llms-full.txt.

## Workflow

1. Set up once: install High Native (`hn --version` shows it is there). The installer is at https://highnative.pages.dev/download.html and needs nothing first.
2. Write `name.hn`.
3. Run `hn name.hn --check` and fix every message.
4. Put checks in actions named `test_...` and run `hn name.hn --test`.
5. Run `hn name.hn`. A program with a `page` is a website at `http://127.0.0.1:8000` (or the next free port). Saving the file updates open pages.

The installer makes double-clicking a `.hn` file run it (Linux, Windows, macOS; `hn --remove-setup` turns it off). The first double-click of a new or edited file asks before running it.

Other commands: `--python` shows the translation; `hn --install <folder or https git address>` adds a library. `HN_PORT` and `HN_NO_BROWSER=1` are read from the environment.

## Mistakes models make

- No `else`, `elif`, `return`, `def`, `class`, `import`, `break`, `continue`, `+=`, `==`, `!=`, `<`, `>`. Use `otherwise`, `or_if`, `answer:`, `define`, `thing`, `get`, `stop`, `skip`, `is`, `is_not`, `is_less_than`, `is_more_than`, `is_at_least`, `is_at_most`.
- Every simple line ends with `;`. A block `{ }` has no `;` after it.
- Only the first input of an action may be written bare. Name the rest: `add(x, to: list);`
- `{ }` inside text takes one name only, never an expression or `car.colour`. Set a name first. A literal brace is `{{` or `}}`.
- Lists count from 1.
- `set` creates and changes. Inside an action or page, replacing an outside name needs `set outside name = ...;`. Changing an entry (`set m["a"] = 1;`) or `add` to an outside list does not.
- Money and plain numbers cannot be added: start totals at `$0`. Money times a number is fine.
- A name keeps one kind of value. `+` does not join text and numbers; use `"{name}"` or `to_text`.
- Do not mix `and` with `or` without parentheses.
- `true`/`false`/`null` are `yes`/`no`/`nothing`.
- A website cannot use `ask`, `ask_number` or `confirm`; use boxes and buttons.
- `try` handlers are written `if_it_fails`, not `catch`.

## Syntax

```hn
// comment
set count_of_guests = 3;
set price = $4.50;                       // money: any currency symbol
set names = ["Ada", "Ben"];              // list
set menu = {"tea": $2, "coffee": $3};    // map
set ready = yes;
set empty = nothing;
set letter = """
Dear {count_of_guests} guests,
text over several lines.
""";

if (count_of_guests is_more_than 2 and ready) {
    show("Busy.");
} or_if (count_of_guests is 0) {
    show("Quiet.");
} otherwise {
    show("Fine.");
}

repeat 3 times { show("hi"); }
set n = 0;
while (n is_less_than 3) { add(1, to: n); }
repeat { add(1, to: n); if (n is 5) { stop; } }
for_each name in names {
    if (name is "Ben") { skip; }
    show("{position}. {name}");          // position: number of the current item
}
for_each drink in menu { set cost = menu[drink]; show("{drink} {cost}"); }   // keys of a map

define total using (amount, extra = 0) {
    answer: amount + extra;
}
set a = total(5);
set b = total(5, extra: 2);

define ends using (items) { answer: smallest(items), largest(items); }
set low, high = ends([3, 9, 2]);
```

Expressions: `+ - * /` and parentheses; `7 / 2` is `3.5`; `and`, `or`, `not`; `x contains y` (list, set, group or text; not a map); `list[1]`, `text[1]` (`-1` is the last one), `"ab" * 3`, `map["key"]` (a missing key gives `nothing`); `value.field`.

### Actions as values, one-line actions, values one at a time

```hn
define double using (n) { answer: n * 2; }
set f = double;                                    // no parentheses: the action itself
set x = f(4);                                      // inputs in order, no names
set tens = change_each([1, 2], with: using (v): v * 10);
set big = keep_only([1, 5, 9], where: using (v): v is_more_than 3);
set all = combine([1, 2, 3], with: using (sum, v): sum + v, start: 0);

define counting { set i = 1; repeat { give: i; add(1, to: i); } }
for_each i in counting() { if (i is_more_than 3) { stop; } show(i); }
```

A one-line action (`using (v): expression`) holds one expression and can read outside names. It is a value only: `define name using (v): expression;` is a mistake, so a named action always has `{ }`. A name set inside an action cannot reuse an outside name. `define` may also go inside an action or page: it reads the names around it, is called with inputs in order, and cannot replace them. An action using `give:` cannot use `answer:`.

### Your own kinds of thing

```hn
thing Car using (make, colour = "red") {
    define paint using (new_colour) { set this.colour = new_colour; }
    define label { set m = this.make; set c = this.colour; answer: "{c} {m}"; }
}
thing Van from Car using (load = 0) { }           // has everything a Car has
set van = Van("Ford", load: 3);
van.paint("blue");
show(van.label());
set van.colour = "green";
```

### Changing things inside things

```hn
set grid = [[1, 2], [3, 4]];
set grid[2][1] = 9;
set shop = {"owner": {"name": "Ada"}};
set shop["owner"]["name"] = "Ben";
add(5, to: grid[1]);
```

### Problems

```hn
try {
    fail("None left", kind: "stock");
} if_it_fails ("stock") {
    show("We will restock.");
} if_it_fails {
    set why = problem_message();
    show(why);
} afterwards {
    show("This always runs.");
}
```

Built-in kinds: `"maths"`, `"file"`, `"web"`, `"database"`, `"check"`, `"other"`. `problem_kind()` gives the kind. An uncaught problem stops the program.

### Dates and times

`today`, `tomorrow`, `yesterday`, `now`, `date("5 March 2027")`. Add or take away with a unit: `today + 3 days` (`seconds minutes hours days weeks months years`; time units need a time such as `now`). Parts: `.year .month .day .weekday .hour .minute .second`.

### Saving

`keep tasks = [];` at the top of the file, outside `{ }`. The value is saved in `name.kept.json` and survives restarts; the written value is used only the first time. `keep attempts = 3, was: tries;` renames.

### Several files and libraries

```text
get checkout from actions;     // one action from actions.hn
get from greetings;            // all of greetings.hn, or an installed library
```

`get` brings in actions and things only. A library is a folder named like its main file (`greetings/greetings.hn`).

## All built-in actions

`[x]` marks an optional input. The first input listed may be written without its name.

**Screen and keyboard (command line):** `show(value)` · `ask(question, [at_least], [at_most])` text (limits are lengths) · `ask_secret(question, [at_least], [at_most])` · `ask_number(question, [at_least], [at_most])` · `ask_whole_number(question, [at_least], [at_most])` · `ask_choice(question, from)` one item of a list or key of a map · `confirm(question)` yes/no · `end_program()`

**Lists, maps, sets:** `add(value, to)` · `remove(value, from)` · `count(value)` · `sort_a_to_z(list)` · `sort_z_to_a(list)` · `sort_low_to_high(list)` · `sort_high_to_low(list)` (these four change the list) · `reverse(items)` (changes it) · `insert_item(items, place, item)` · `remove_at(items, place)` gives the removed item · `unique_items(items)` · `copy_of(value)` · `numbers(from, to)` · `part_of(value, from, to)` both ends included · `position_of(item, in)` or `nothing` · `count_of(item, in)` · `keys_of(map)` · `values_of(map)` · `merge_maps(first, with)` · `pair_up(first, with)` · `sum_of(items)` · `largest(items)` · `smallest(items)`

**With actions:** `change_each(items, with)` · `keep_only(items, where)` · `find_first(items, where)` · `combine(items, with, [start])` · `sort_by(items, by)` gives a new list · `first_items(items, count)`

**Sets and fixed groups:** `unique_set([items])` · `fixed_group(items)` cannot change · `items_in_both(first, second)` · `items_in_either(first, second)` · `items_only_in(first, without)`

**Text:** `lowercase(text)` · `uppercase(text)` · `capitalise(text)` · `trim_spaces(text)` · `count_characters(text)` · `split_text(text, by)` · `join_text(items, by)` · `replace_text(text, find, with)` · `starts_with(text, start)` · `ends_with(text, end)` · `lines_of(text)` · `pad_text(text, to)` · `format_number(number, places)` · `to_text(value)` · `to_number(text)` · `is_number(text)` · `find_pattern(text, pattern)` · `has_pattern(text, pattern)` · `replace_pattern(text, pattern, with)` (Python patterns)

**Maths and chance:** `remainder(number, by)` · `whole_divide(number, by)` · `round_number(number, [places])` · `round_down(number)` · `round_up(number)` · `absolute(number)` · `square_root(number)` · `power(number, to)` · `logarithm(number, [base])` · `sine(degrees)` · `cosine(degrees)` · `tangent(degrees)` · `pi()` · `bits_and(number, with)` · `bits_or(number, with)` · `bits_one_only(number, with)` · `shift_left(number, by)` · `shift_right(number, by)` · `random_number(from, to)` · `random_choice(from)` · `make_currency(letters)` (then write `KSh500`)

**Passwords:** `protect(password)` gives a form safe to store · `matches(password, against)`

**Files (inside the program's folder; writing only .txt .csv .json .md .log):** `read_file(name)` · `write_file(name, text)` · `add_to_file(name, text)` · `read_csv(name)` · `write_csv(name, rows)` · `file_exists(name)` · `delete_file(name)` · `make_folder(name)` · `list_files([inside])`

**Data and the outside world:** `to_json(value)` · `from_json(text)` · `get_web(address, [headers])` · `send_web(address, data, [headers])` · `run_sql(file, command, [values])` SQLite; `file` ends in `.db`; write `?` for values; gives a list of maps · `run_program(name, [inputs])` · `program_inputs()` · `environment_value(name)`

**Time, problems, tests:** `date(text)` · `time_in(zone)` such as `"Africa/Lagos"` · `make_time(text, [zone])` · `in_zone(time, zone)` · `wait(seconds)` · `fail(message, [kind])` · `problem_message()` · `problem_kind()` · `check_that(condition, [message])`

To run slow lines at the same time: `together { set a = get_web(x); set b = get_web(y); }` (only `set name = ...;` lines inside).

**Python's library without writing Python:** `use_python("math.gcd", inputs: [12, 18])` calls anything Python can import; `inputs` is a list, in order. A name that is not a function gives its value: `use_python("math.pi")`.

**Signs on your own things:** give a thing actions named `plus`, `minus`, `times`, `divide`, `equals` or `less_than`, each taking the other value. `equals` also decides `is_not` and `contains`; `less_than` decides `is_more_than`, `is_at_least` and `is_at_most` between two things of that kind. Sorting does not use them: use `sort_by`.

**Desktop windows and games** (needs tkinter): `window_open(title, [width], [height])` · `window_label(text)` · `window_button(label, does)` · `window_box(label)` · `window_value(box)` · `window_set(part, text)` · `window_circle(x, y, radius, [colour])` · `window_rectangle(x, y, width, height, [colour])` · `window_line(x, y, to_x, to_y, [colour])` · `window_text(text, x, y, [colour])` · `window_clear()` · `window_on_key(does)` action takes the key's name · `window_on_click(does)` action takes x and y · `window_every(seconds, does)` · `window_show()` keeps it open (call it last) · `window_close()`. `does:` takes an action's name without parentheses.

**Your own Python:** `use_file("sums.py");` at the top makes its functions actions. This reaches any Python library.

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

**Blocks:** `section name { }` · `columns { }` · `card { }` · `top_menu { }` · `header { }` · `footer { }` · `sidebar { }` · `main_area { }` · `article_area { }` · `search_area { }` · `address_area { }` · `sentence { }` (parts on one line) · `form_area { }` · `fold_out(title) { }` · `popup(label) { }` · `tabs { tab("One") { } tab("Two") { } }` · `drawing(300, height: 200) { }`

**Text:** `heading(text)` · `subheading(text)` · `small_heading(text)` · `show(value)` · `strong_text(text)` · `italic_text(text)` · `small_text(text)` · `highlighted_text(text)` · `underlined_text(text)` · `deleted_text(text)` · `inserted_text(text)` · `superscript_text(text)` · `subscript_text(text)` · `keyboard_text(text)` · `code_block(text)` · `quote(text, [by])` · `abbreviation(short, meaning)` · `time_text(value)` · `line_break()` · `divider()` · `progress_bar(value, out_of)` · `meter(value, out_of)`

**Lists and tables:** `bullet_list(items)` · `numbered_list(items)` · `definition_list(items)` (a map) · `check_list(label, from)` gives the ticked list · `table(rows, [headings], [caption], [totals], [row_headings])` · `wide_cell(text, [across], [down])` used as a cell

**Pictures and media (files kept next to the program):** `picture(file, description, [to], [caption], [small])` · `video(file, description, [loop], [autoplay], [muted], [subtitles], [cover])` · `audio(file, description, [loop], [autoplay])` · `embed(address, title)` https only · `download_link(text, file)` · `link(text, to, [new_tab], [icon], [as_button])`

**Boxes** (`set x = ...`): `text_box(label, [optional], [suggestions], [start], [off], [locked], [at_most])` · `long_text_box(label, [optional], [start], [off], [locked], [at_most])` · `number_box(label, [at_least], [at_most], [optional], [start], [off], [locked])` · `email_box(label, [optional], [start], [off], [locked])` · `password_box(label, [optional])` · `date_box(label, [optional], [start], [off], [locked])` gives a date · `time_box(label, [optional], [start], [off], [locked])` · `month_box(label, [optional], [start], [off], [locked])` · `week_box(label, [optional], [start], [off], [locked])` · `web_address_box(label, [optional], [start], [off], [locked])` · `phone_box(label, [optional], [start], [off], [locked])` · `search_box(label, [optional], [start], [off], [locked])` · `colour_box(label)` · `slider(label, from, to)` · `drop_down(label, from, [start], [off])` (a map of lists makes groups) · `radio_buttons(label, from, [start], [off])` · `checkbox(label, [start], [off])` gives yes/no · `file_box(label, [optional])` gives the saved name or `nothing` · `files_box(label, [optional])` gives a list · `hidden_box(value)` visitors can change it

**Buttons:** `button(label) { }` · `reset_button(label)` · `off_button(label)` · `go_to(to)`

**Page settings:** `theme(name)` · `page_title(text)` · `page_description(text)` · `page_language(code)` · `page_direction(direction)` `"right_to_left"` or `"left_to_right"` · `page_icon(file)` · `page_picture(file, website)` · `hide_from_search()`

**Inside `drawing`:** `draw_circle(x, y, radius, [colour])` · `draw_rectangle(x, y, width, height, [colour])` · `draw_line(x, y, to_x, to_y, [colour])` · `draw_text(text, x, y, [colour])`

**Styles** (top of the file, websites only): `style target { name: "value"; }` or `style target state { }`. Targets: `page heading subheading small_heading text strong_text small_text link picture button card columns top_menu header footer sidebar main_area article_area search_area address_area sentence tabs popup message table cell table_heading list quote code_block form_box label divider drawing video`, a section name, or a `style_name` (`button("Buy", style_name: "buy") { }`, `heading("Sale", style_name: "sale");`, then `style buy { }`). One thing inside another: `style link in footer { }`. States: `pointed_at chosen pressed on_phones on_tablets in_dark_mode switched_off ticked placeholder selected_text`. Movements: `movement wiggle { start { rotate: "0deg"; } halfway { rotate: "5deg"; } end { rotate: "0deg"; } }`, used with `move: "wiggle"; lasting: 2; repeating: "yes";`. Names: `colour background_colour space_inside space_around place` (left/centre/right) `size` (tiny small medium large huge or a number) `bold rounded font` (plain serif typewriter), `gradient` ("orange to pink"), `shadow` (small medium large no), `shape` (circle triangle diamond hexagon), `frosted` and `smooth` ("yes" or "no"), text `size: "18 to 40"` (grows with the screen), and any CSS property with underscores (`border_radius`).

**Your own front-end files:** `use_file("style.css");` and `use_file("effects.js");` at the top, `use_file("part.html");` inside a page where it should appear. Use these for animation or anything High Native lacks. Give your own HTML buttons `type="button"`.

**Accounts:** `sign_up(name, password: secret)` makes an account and signs in (`no` if the name is taken; passwords are 8 to 200 characters). `sign_in(name, password: secret)` gives yes/no. `sign_out()`. All three only inside a button. `signed_in_name()` gives the name or `nothing`; check it before showing or changing anything private. While signed in, `keep_for_visitor` belongs to the account; signing out clears it from the browser.

`change_password(old, new_password)` and `delete_account(password)` give yes/no. For a forgotten password (account names must be email addresses): `send_reset_code(name)`, then `reset_password(name, code, new_password)` gives yes/no. All inside buttons.

```hn
keep notes = {};
page home {
    set me = signed_in_name();
    if (me is nothing) {
        set name = text_box("Name");
        set secret = password_box("Password");
        button("Create account") { set made = sign_up(name, password: secret); if (not made) { show("That name is taken."); } }
        button("Sign in") { set ok = sign_in(name, password: secret); if (not ok) { show("Wrong name or password."); } }
    } otherwise {
        heading("Hello {me}");
        set note = text_box("Note", start: "");
        button("Save") { set outside notes[me] = note; }
        button("Sign out") { sign_out(); }
    }
}
style heading { appear: "rise"; }
```

**Email:** `send_email(to, subject: "Hi", text: "Hello")`. The computer needs `HN_EMAIL_SERVER` (`host:port`) and `HN_EMAIL_FROM`, and `HN_EMAIL_USER` / `HN_EMAIL_PASSWORD` if the provider asks. Never write them in the program.

On a website email sends in the background, so `try` can't catch a failed send.

**Payments:** `start_payment(amount, currency, email)` goes to the checkout and returns to the same page. There, `take_payment(reference)` gives the amount once, or `nothing`. Check the amount before giving anything. The owner sets `HN_PAYMENTS` to a provider plug-in file, or `test` to try it without money.

```hn
keep orders = [];
page home {
    set reference = address_value("reference");
    if (reference is nothing) {
        set email = text_box("Email");
        button("Pay 5000") { start_payment(5000, currency: "NGN", email: email); }
    } otherwise {
        button("Confirm my payment") {
            set paid = take_payment(reference);
            if (paid is 5000) { add(reference, to: orders); show("Thank you."); }
            otherwise { show("I can't see that payment yet."); }
        }
    }
}
```

**Other websites:** `go_to_website("https://...")` inside a button. `address_value(name)` reads `?name=` from the address.

**Publishing:** `hn --publish program.hn` makes plain files for a site that only shows things (Cloudflare Pages, Vercel, shared hosting), or a server package for one that keeps or receives anything (a host that runs Python and keeps a disk).

**Effects:** `appear: "fade"`, `"rise"` or `"zoom"` in a `style` block. Buttons already update the page without reloading.

`icon:` on a link is "home", "car", "palette", "pin" or "arrow"; `as_button: yes` makes it look like a button. `top_menu` is a bar, and a `strong_text` first inside it sits at the left as the site name.

**3D:** `box_shape(x, y: 0, z: 0, width: 2, height: 1, depth: 1, colour: "red")` and `wheel_shape(x, y: 0, z: 0, radius: 1, width: 0.5)` make shapes (y is up). All six numbers of a box and all five of a wheel are required. `show_3d(shapes, description: "A car", on_scroll: yes)` draws them: drag or arrow keys spin, and `on_scroll` assembles them in list order as the page scrolls. Put it in the first of two `columns` to keep it on the left. See examples/car.hn.

`colour_grid({"Red": "#c00"}, chosen: "Red")` shows colour squares and gives the name just clicked, or `nothing`. `curve_shape([[x, bottom, top, half_width], ...], colour: "red")` makes a smooth body. `box_shape` takes `glows: yes`; `wheel_shape` takes `spokes: 5`.

`curve_shape` also takes a fifth number in each slice (half width at the top), `finish:` "paint", "glass", "matte" or "metal", and `arches: [[x, y, radius]]` to cut wheel openings. `show_3d(shapes, description: "A car", look: "blueprint", behind_page: yes, on_scroll: yes)` draws line art behind the whole page that comes together as you scroll; give each `section` after it a little text, as each takes most of a screen. On narrow screens the links in a `top_menu` fold behind a menu button.

## Words you cannot use as names

`set keep keep_for_visitor if or_if otherwise repeat times stop skip while try if_it_fails afterwards give answer define using thing get from together for_each in position outside was is is_not is_more_than is_less_than is_at_least is_at_most contains and or not nothing yes no today tomorrow yesterday now page section button columns card top_menu header footer sidebar main_area article_area search_area address_area sentence tabs tab form_area popup drawing fold_out style movement`

You also cannot define an action or thing with a built-in action's name.

## What High Native cannot do

High Native does not host websites or include any payment company's plug-in. A published website runs as one server with its data in files, so it suits small sites. Say so plainly if a request needs more.
