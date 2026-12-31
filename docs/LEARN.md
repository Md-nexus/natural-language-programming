# Learn High Native

This takes you from nothing to building your own programs and websites. You don't need to have written code before. Type each example yourself and run it. Look up any action in [REFERENCE.md](REFERENCE.md).

## 1. Get ready

Install High Native from the website's download page, then check it with `hn --version`. 64-bit Linux needs nothing else first; other computers need Python 3.10 or newer.

If you have the source code instead, run `pip install -r requirements.txt` once in its folder, and type `./hn` where this guide says `hn` (on Windows, `hn`).

To run programs by double-clicking them, also run this once: `hn --setup` (from the source code, `python3 hn.py --setup`). It works on Linux, Windows and macOS.

## 2. Your first program

Make a file called `hello.hn` with this in it:

```hn
show("Hello!");
```

Run it with `hn hello.hn`. `show` is an **action**: it does a job. What it works on goes in parentheses. Text goes in quotes. Every instruction ends with `;`.

## 3. Names

`set` gives a name to a value so you can use it again.

```hn
set city = "Lagos";
set guests = 3;
set guests = guests + 1;
show("{guests} people are visiting {city}.");
```

A name in `{ }` inside text is replaced by its value. A name holds one kind of thing: once `guests` is a number, it stays a number.

The kinds you will meet first:

| Kind | Written as |
| --- | --- |
| Text | `"tea"` |
| Number | `5`, `2.5` |
| Money | `$3`, `₦1500` |
| Yes or no | `yes`, `no` |
| Nothing yet | `nothing` |

## 4. Asking questions

```hn
set name = ask("What is your name?");
set age = ask_number("How old are you?", at_least: 0);
show("Hello {name}, you are {age}.");
```

The second input, `at_least:`, has its name written. Only the first input of an action can go without one.

## 5. Making decisions

```hn
set age = ask_number("How old are you?");
if (age is_at_least 18) {
    show("Come in.");
} or_if (age is_at_least 13) {
    show("Come in with an adult.");
} otherwise {
    show("Sorry.");
}
```

The `{ }` hold what happens. Compare with `is`, `is_not`, `is_more_than`, `is_less_than`, `is_at_least`, `is_at_most`. Join questions with `and`, `or`, `not`. If you use `and` with `or`, add parentheses to show what belongs together.

## 6. Lists and maps

A list is values in order, counted from 1.

```hn
set shopping = ["rice", "beans"];
add("yam", to: shopping);
remove("rice", from: shopping);
set first = shopping[1];
set how_many = count(shopping);
show("{how_many} things, starting with {first}.");
```

A map looks one thing up by another.

```hn
set menu = {"tea": $2, "coffee": $3};
set drink = ask_choice("Which drink?", from: menu);
set price = menu[drink];
show("That is {price}.");
```

## 7. Doing things again

```hn
repeat 3 times { show("Knock."); }

set tries = 0;
while (tries is_less_than 3) { add(1, to: tries); }

for_each friend in ["Ada", "Ben"] {
    show("{position}. {friend}");
}

repeat {
    set word = ask("Type stop to finish:");
    if (word is "stop") { stop; }
}
```

`stop` leaves a loop. `skip` jumps to its next turn.

## 8. Your own actions

When you have steps you use more than once, give them a name.

```hn
define bill using (price, tip = $0) {
    answer: price + tip;
}
set a = bill($10);
set b = bill($10, tip: $2);
show("{a} and {b}");
```

`using` lists what the action needs; `tip = 0` makes one optional. `answer:` is what comes out. Names made inside an action stay inside. To replace a value from outside, write `set outside`:

```hn
set visits = 0;
define visit { set outside visits = visits + 1; }
visit();
visit();
show(visits);
```

An action can also be handed to another action, often written in one line:

```hn
set doubled = change_each([1, 2, 3], with: using (n): n * 2);
set small = keep_only(doubled, where: using (n): n is_less_than 5);
show(small);
```

## 9. Your own kinds of thing

```hn
thing Dog using (name, tricks = 0) {
    define learn { set this.tricks = this.tricks + 1; }
}
set rex = Dog("Rex");
rex.learn();
set count_now = rex.tricks;
show("Tricks: {count_now}");

thing Puppy from Dog { }
set bo = Puppy("Bo");
bo.learn();
```

`this` means the thing itself. A `Puppy` can do everything a `Dog` can.

## 10. When things go wrong

```hn
try {
    set answer_given = ask("A number?");
    set number = to_number(answer_given);
    show("Twice that is:");
    show(number * 2);
} if_it_fails {
    show(problem_message());
} afterwards {
    show("Done.");
}
```

`fail("message", kind: "stock")` reports your own problem, and `if_it_fails ("stock") { }` catches only that kind.

## 11. Remembering

`keep` is like `set`, but the value is still there next time you run the program.

```hn
keep tasks = [];
set task = ask("New task?");
add(task, to: tasks);
show(tasks);
```

It is saved in a file next to your program. Delete that file to start again.

## 12. Dates

```hn
set due = today + 2 weeks;
set day = due.weekday;
show("Due {due}, a {day}.");
```

## 13. More tools

- **Files:** `write_file("notes.txt", text: "Hi");` then `set t = read_file("notes.txt");`
- **Web services:** `get_web(address)` and `from_json(text)`
- **A database:** `run_sql("shop.db", command: "...", values: [...])`
- **Text over several lines:** put `"""` before and after
- **Sets:** `unique_set([1, 2, 2])` keeps each item once
- **One value at a time:** an action that says `give:` hands out values as they are wanted
- **Python:** `use_file("sums.py");` turns its functions into actions

## 14. Splitting and sharing your work

Put actions in another file, say `actions.hn`, and bring them in:

```text
get from actions;
get bill from actions;
```

A **library** is a folder such as `greetings/` holding `greetings.hn`. Install one with `python3 -m highnative --install <folder or https address>`, then `get from greetings;`. Only install libraries you trust.

## 15. Testing

```hn
define add_tax using (price) { answer: price * 1.1; }
define test_tax { check_that(add_tax(10) is 11, message: "Tax is wrong"); }
```

Run `./hn program.hn --test`. Nobody is there to type, so the program stops at its first question and the tests run.

## 16. Your first website

A program with a page is a website.

```hn
keep guests = [];

page home {
    heading("My Party");
    set name = text_box("Your name");
    button("I am coming") {
        add(name, to: guests);
        show("See you, {name}!");
    }
    bullet_list(guests);
    link("Where is it?", to: place);
}

page place {
    heading("Where");
    show("12 Palm Street");
    link("Back", to: home);
}
```

Run it and your browser opens. Change the file, save, and the page updates.

The page runs from the top each time someone visits or clicks. The button's `{ }` runs only when it is clicked.

## 17. Arranging a page

```hn
page home {
    top_menu { link("Home", to: home); link("About", to: about); }
    columns {
        card { subheading("Bread"); show($2); }
        card { subheading("Honey"); show($6); }
    }
    section about {
        fold_out("Opening hours") { show("Nine to five."); }
        tabs {
            tab("Today") { show("Open"); }
            tab("Sunday") { show("Closed"); }
        }
    }
    footer { small_text("Thank you"); }
}
```

## 18. Making it look right

Start with a theme, then change what you like.

```hn
theme("sunset");

page home { heading("Welcome"); button("Go") { } }

style heading { colour: "darkred"; place: "centre"; size: "huge"; }
style button pointed_at { background: "black"; }
style page on_phones { space_inside: 8; }
```

Any CSS property also works, written with underscores. You can add your own files with `use_file("style.css");` or `use_file("effects.js");`.

## 19. Each visitor's own things

`keep` is shared by everyone. `keep_for_visitor` gives each browser its own, such as a basket.

```hn
keep_for_visitor basket = [];

page home {
    button("Add bread") { add("bread", to: basket); }
    bullet_list(basket);
}
```

## 20. A page for every item

```hn
page home { link("Read about tea", to: post("Tea")); }
page post using (title) { heading(title); link("Back", to: home); }
```

Anyone can type any address, so check a value before trusting it.

## Practise on a bigger program

- [Build your own car website](BUILD_A_CAR_SITE.md)
- [Build a shop till](BUILD_A_MARKET.md)

## What it can't do yet

Putting a website online (`--publish`) and taking payments through a plug-in are described in
[WEBSITES.md](WEBSITES.md). Accounts (`sign_up`, `sign_in`) and `send_email` are described in
[REFERENCE.md](REFERENCE.md).

## A small window

```hn
set score = 0;
define press {
    set outside score = score + 1;
    window_set(label, text: "Score: {score}");
}
window_open("Clicker", width: 300, height: 120);
set label = window_label("Score: 0");
window_button("Add one", does: press);
window_show();
```

This needs a screen. On Ubuntu, first run `sudo apt install python3-tk`.
