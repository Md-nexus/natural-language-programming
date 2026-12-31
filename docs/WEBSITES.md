# Websites (release 1, design in progress)

A first version works, on your own computer. Saving the file updates open pages. Try it:

```sh
./hn examples/cafe.hn
```

A program with a page is a website. It opens on the page called `home`.

```
keep guests = [];

page home {
    heading("Mama's Kitchen");
    link("See our drinks", to: drinks);

    set name = text_box("Your name");

    button("Sign the guest book") {
        add(name, to: guests);
    }

    for_each guest in guests {
        show(guest);
    }
}

page drinks {
    heading("Drinks");
    link("Back", to: home);
}
```

## Parts of a page

| Part | What it does |
| --- | --- |
| `heading(text)` | A large title |
| `show(value)` | Ordinary text. Inside a button, it appears under that button (at the top of the page after `go_to`) |
| `picture(file, description: ...)` | A picture kept next to your program |
| `link(text, to: name)` | Goes to a page, or to a section |
| `section name { }` | A named part of a page |
| `set x = text_box(label)` | Lets the visitor type something |
| `set x = drop_down(label, from: list)` | Picks one from a dropdown |
| `set x = radio_buttons(label, from: list)` | Picks one, with every choice showing |
| `set x = checkbox(label)` | Ticked gives yes, unticked gives no |
| `set x = number_box(label, at_least: 1)` | A number; `at_least` and `at_most` are optional |
| `button(label) { }` | Runs its block when clicked |
| `theme(name)` | Colours for the whole site: plain, forest, ocean, sunset or night |
| `top_menu { }` | A bar across the top that stays put; a `strong_text` first inside it is the site name. On phones its links fold behind a menu button |
| `link(..., icon: "home", as_button: yes)` | A link with an icon (home, car, palette, pin, arrow) or the look of a button |
| `columns { }` | Puts what is inside side by side; stacks on a phone |
| `card { }` | A boxed group |
| `bullet_list(list)` | A list with dots |
| `table(rows, headings: ...)` | A table from a map, or from a list of rows |
| `go_to(name)` | Moves to a page from inside a button |

## More parts

| Part | What it does |
| --- | --- |
| `subheading(text)`, `small_heading(text)` | Smaller titles |
| `strong_text(text)`, `small_text(text)` | Bold text and fine print |
| `quote(text, by: name)`, `code_block(text)`, `divider()` | A quotation, code, a line across |
| `numbered_list(list)`, `progress_bar(3, out_of: 10)` | A numbered list, a progress bar |
| `video(file, description: ...)`, `audio(file, description: ...)` | Plays your own files |
| `embed(address, title: ...)` | Another site inside yours, such as a map |
| `link(text, to: "https://...")` | A link to another website, email (`mailto:`) or phone (`tel:`) |
| `page_title(text)`, `page_description(text)` | For the browser tab and search engines |
| `page_language("fr")` | The language of the page. English unless you say otherwise |
| `page_icon(file)` | The small picture on the browser tab |
| `picture(file, description: d, to: menu)` | A picture you can click. `to:` works as in `link` |
| `header { }`, `footer { }`, `sidebar { }` | Areas of a page |
| `fold_out(title) { }` | A part that opens when clicked |

More boxes: `long_text_box`, `email_box`, `password_box`, `date_box`, `time_box`, `colour_box` and `slider(label, from: 1, to: 10)`. Add `optional: yes` to let a text, number, email, password, date or time box stay empty. An empty `date_box` gives `nothing`.

## Your own files (optional)

Nothing needs these. They are there for what High Native can't do yet.

| Line | What happens |
| --- | --- |
| `use_file("style.css");` | Your looks, on every page, or one page if written inside it |
| `use_file("effects.js");` | Your JavaScript, in the same way |
| `use_file("banner.html");` | Your piece of page, where the line is |
| `use_file("sums.py");` | Its functions become actions. Written at the top |

Files sit next to your program. Your HTML sits inside the page's form, so give your own buttons `type="button"` and don't add another form.

## Rules

- A page is written `page home`: the word for what it is, then its name.
- A page and a section can't share a name.
- `keep` is shared by everyone. `keep_for_visitor` gives each visitor their own value, such as a basket. Both are remembered after a restart. A visitor is one browser until they sign in; then their values belong to their account.
- If a page shows a button for each item of a shared list, another visitor's change can move the buttons before you click. Accounts and data work will need to fix this.
- Names set inside a page belong to that page. Use `set outside` to change an outside value.
- A page runs again on every visit and every click. Code above a button runs before the button's block.
- Every text box and number box on a page must be filled in before any button on it works.
- `ask`, `ask_number` and `confirm` wait for the keyboard, so they don't work on a page.

## Road to industry standard

The goal for release 1: the kinds of website people build with HTML, CSS, JavaScript and a server language.

- [x] Forms: text, long text, number, date, email, dropdown, radio buttons, checkbox, optional boxes, file upload
- [x] Layout: lists, tables, columns, cards, top menu, footer, spacing and sizes
- [x] Looks: themes, and your own colours, fonts and spacing
- [ ] Interaction: done are updating without reloading, tabs, popups, fold-outs and effects on scroll. Left: timers on a page
- [ ] Data: private values for each visitor, accounts and password reset are done. Left: a shared database for larger sites
- [ ] Publishing: `--publish` is done. Left: hosting itself, search engines, accessibility
- [x] Services: email, payments through a plug-in, other websites' data
- [x] Your own HTML, CSS, JavaScript and Python files working alongside `.hn` files
- [ ] Connecting a back end: Supabase, Firebase, your own server, PHP
- [ ] Showpiece effects: scroll assembly and a car you can customise are done. Left: coming apart piece by piece, ordering

## Target websites for release 1

- A business website: pages, menu, pictures, contact form
- An online shop: products, basket, orders, payment
- A blog: a list of posts, a page for each post, a way to write new ones

## To decide

- A first line such as `website "Mama's Kitchen";` (proposed, optional)

## More page parts

| Write | What it does |
| --- | --- |
| `sentence { show("Read "); strong_text("this"); }` | Puts parts on one line, so a word can be strong or a link |
| `bullet_list(["a", ["b"]])` | A list inside a list goes under the item before it (numbered lists too) |
| `wide_cell("Total", across: 2)` | A table cell spanning columns |
| `tabs { tab("One") { } tab("Two") { } }` | Tabs |
| `popup("More") { }` | A button that opens a box |
| `form_area { }` | A separate form: its button sends only its own boxes |
| `drawing(300, height: 200) { }` | A drawing, using the shapes below |
| `draw_circle(x, y: , radius: )`, `draw_rectangle(x, y: , width: , height: )`, `draw_line(x, y: , to_x: , to_y: )`, `draw_text(t, x: , y: )` | Shapes. `colour:` is optional |
| `set f = file_box("Photo");` | File upload, up to 5 MB. Gives the saved name in `uploads/`, once a button is pressed |
| `page_picture(file, website: "https://...")` | The picture shown when the page is shared |

## Pages made from data

```
page home { link("Tea", to: post("Tea")); }
page post using (title) { heading(title); }
```

The value is part of the address, so anyone can type any value. Check it before trusting it.

| Also | What it does |
| --- | --- |
| `italic_text(t)`, `highlighted_text(t)`, `line_break()` | Text |
| `definition_list({"Tea": "Hot"})`, `meter(2, out_of: 5)` | Words with meanings, and a gauge |
| `wide_cell(t, down: 2)`, `table(rows, caption: "Prices")`, `picture(f, description: d, caption: c)` | Tables and captions |
| `download_link("Menu", file: "menu.pdf")` | Lets a visitor download a file |
| `set picks = check_list("Toppings", from: ["a", "b"]);` | Several choices. Gives a list |
| `text_box("Town", suggestions: ["Lagos"])` | Offers suggestions while typing |
| `web_address_box`, `phone_box`, `search_box`, `month_box`, `week_box` | More boxes |

## Box settings

| Setting | What it does | On |
| --- | --- | --- |
| `start: x` | What the box holds to begin with | Text, number, date, time and other typed boxes (not password), `checkbox`, `drop_down`, `radio_buttons` |
| `off: yes` | Switched off: it can't be used, and gives its starting value | The same boxes |
| `locked: yes` | Can be read but not changed | Typed boxes |
| `at_most: 20` | Longest text allowed | `text_box`, `long_text_box` |

`drop_down("Food", from: {"Fruit": ["fig"], "Nuts": ["kola"]})` shows the choices in groups.

## Areas, text marks and page settings

| Write | What it does |
| --- | --- |
| `main_area { }`, `article_area { }`, `search_area { }`, `address_area { }` | Areas that search engines and screen readers know |
| `superscript_text`, `subscript_text`, `deleted_text`, `inserted_text`, `underlined_text`, `keyboard_text` | Text marks; inside `sentence { }` they stay on one line |
| `abbreviation("HN", meaning: "High Native")`, `time_text(today)` | A short form, and a date or time |
| `page_direction("right_to_left")` | For Arabic, Hebrew and others |
| `hide_from_search()` | Asks search engines not to list the page |

## Buttons, links, tables and media

| Write | What it does |
| --- | --- |
| `reset_button("Clear")`, `off_button("Sold out")` | Puts boxes back; a button that can't be pressed |
| `set x = hidden_box(value)` | Carries a value with the form. A visitor can change it, so check it |
| `set photos = files_box("Photos");` | Several files at once. `uploads/` holds at most 100 MB altogether |
| `link(t, to: a, new_tab: yes)` | Opens in a new tab |
| `table(rows, totals: ["Total", 9], row_headings: yes)` | A last row for totals; the first column as headings |
| `video(f, description: d, loop: yes, autoplay: yes, subtitles: "a.vtt", cover: "a.png")` | A video that starts by itself has no sound. `audio` takes `loop` and `autoplay` |
| `picture(f, description: d, small: "phone.png")` | A different picture on phones |

## 3D shapes and colour squares

| Write | What it does |
| --- | --- |
| `box_shape(x, y: 0, z: 0, width: 2, height: 1, depth: 1)` | A box. `colour:` and `glows: yes` are optional |
| `curve_shape([[x, bottom, top, half_width], ...], colour: "red")` | A smooth body made from 2 to 40 slices, back to front. Optional: a fifth number for the top half width, `finish:` (paint, glass, matte, metal), `arches: [[x, y, radius]]` |
| `wheel_shape(x, y: 0, z: 0, radius: 1, width: 0.5)` | A wheel. `colour:` and `spokes: 5` are optional |
| `show_3d(shapes, description: "A car")` | Draws the shapes; drag or use the arrow keys to turn them. `look: "blueprint"` draws line art; `behind_page: yes` puts it behind the page (no dragging); `on_scroll: yes` assembles it as you scroll |
| `set pick = colour_grid({"Red": "#c00"}, chosen: "Red");` | Colour squares. Gives the name just clicked, or `nothing` |

With `on_scroll: yes`, the shapes assemble as you scroll through the `columns` they are in. See `examples/car.hn`.

## Putting a website online

`python3 -m highnative --publish program.hn [folder]` chooses one of two kinds, and says why.

| Your website | What you get | Where it can go |
| --- | --- | --- |
| Only shows things | Plain files | Cloudflare Pages, Vercel, Netlify, ordinary web hosting |
| Keeps or receives anything | A server package | A VPS, or an app host with a persistent disk |

Add `--server` to force a server package. The server package includes `PUBLISH.md` with the settings.
It does not work on Cloudflare Pages or Vercel, which can't keep its files. Vercel can build a
Dockerfile, but its instances keep no files, so saved values and accounts would be lost. Do not
deploy a server package there.

One kind of website is the exception: one that saves nothing for everyone, only each visitor's own
values (`keep_for_visitor`). `python -m highnative.vercel program.hn` keeps those in a signed cookie,
so it can run on Vercel. See `Dockerfile.vercel`, which does this for the car website.

For plain files on Vercel, run `vercel deploy` inside the published folder. No settings file is needed.

## Taking payments

Set `HN_PAYMENTS` to a Python file in your program's folder, or to `test` to try the steps without money.
The file has two functions, written from your provider's own guide:

```python
def start(amount, currency, email, reference, return_address):
    ...  # create a checkout with this reference, and return its https address

def check(reference):
    ...  # ask the provider; return {"amount": ..., "currency": ...} if paid, else None
```

Give amounts back in the same units as they came in (some providers count in cents or kobo).
Read secret keys with `os.environ`, never write them in the file. Choose a provider that accepts
businesses in your country. For Paystack, copy `examples/paystack.py` next to your program and set
`HN_PAYMENTS=paystack.py` and `PAYSTACK_SECRET_KEY`. Payments are confirmed when the buyer returns and presses a button;
there is no webhook, so check your provider's dashboard for buyers who never came back.
