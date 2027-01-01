# Building real things

Read [Learn High Native](LEARN.md) first. This guide explains how programs behave once they grow. For complete programs to copy, see the [snippets page](https://highnative.pages.dev/snippets). For every action, see the [reference](REFERENCE.md).

## The way to learn all of it

1. [Learn](LEARN.md): the language, then your first website.
2. This guide: how bigger programs behave.
3. [Websites](WEBSITES.md) and [Styling](STYLING.md): everything a page can do.
4. [Car website](BUILD_A_CAR_SITE.md) and [shop till](BUILD_A_MARKET.md): two whole projects.
5. Snippets for particular problems, and the reference for exact inputs.

## Values keep their kind

A name that holds a number always holds a number. Text and numbers do not join with `+`; put the name inside the text.

```hn
set age = 30;
show("You are {age}.");
set typed = "42";
if (is_number(typed)) {
    set n = to_number(typed);
    set next = n + 1;
    show(next);
}
```

Only one name fits inside `{ }`, so work a value out first, then show it. Money is its own kind: start totals at `$0`, not `0`.

## Names and where they live

A name made inside an action or page belongs to it. An action can read outside names. To replace one, say `outside`. Without it, reusing an outside name is a mistake, so the program cannot change something by accident.

```hn
set visits = 0;
define visit { set outside visits = visits + 1; }
visit();
show(visits);
```

Changing what is inside a list or map (`add`, `set scores["Ada"] = 3;`) needs no `outside`.

## Splitting a big program

Put related actions and things in their own file and bring them in with `get`.

```text
// prices.hn
define with_tax using (price) { answer: price * 1.075; }

// main.hn
get with_tax from prices;
set total = with_tax($100);
show(total);
```

`get` brings in actions and things only, never values. Keep screens in the main file and rules in the others, so the rules can be tested alone.

## Finding mistakes

- `hn file.hn --check` reports mistakes without running. Fix the first message first; later ones often follow from it.
- `hn file.hn --test` runs every action whose name starts `test_`.
- `show` a value just before the line that misbehaves.
- `hn file.hn --python` shows the translation, if you know Python.

When something can fail for reasons outside the program (the internet, a file, a person's typing), wrap it in `try`. Use your own kinds with `fail("…", kind: "stock")` so each handler deals with one thing.

## How a website thinks

A page is a recipe that runs from the top on every visit and every click.

| You want a value to last | Use |
| --- | --- |
| for this run of the page | `set` |
| for one visitor | `keep_for_visitor` |
| for everyone | `keep` |

After a click, boxes start fresh. A button's block is where you store what was typed:

```hn
keep_for_visitor wanted = "";

page home {
    set typed = text_box("Search", optional: yes, start: "");
    button("Search") { set outside wanted = typed; }
    show("Looking for: {wanted}");
}
```

Every required box on a page must be filled before any button works. Put separate forms in `form_area { }`, or mark boxes `optional: yes`.

## Keeping a website safe

- Anyone can type any address, so check what a page with `using` receives before using it.
- `hidden_box` values can be changed by the visitor. Never trust a price from one.
- Check `signed_in_name()` before showing or changing private things, inside buttons too.
- Keep passwords out of your lists: `sign_up` stores them safely, and `protect` and `matches` do it for your own.
- Keep secrets in the computer's settings (`environment_value`), not in the program.
- After a payment, compare the amount paid with the price before giving anything.

## When you need more than High Native has

- `use_python("math.gcd", inputs: [12, 18])` calls anything Python can import.
- `use_file("more.py");` turns your Python functions into actions.
- `use_file("style.css");` and `use_file("effects.js");` add your own front-end files.

## Putting it online

`hn --publish program.hn` makes plain files if the site only shows things, and a server package if it keeps or receives anything. Each folder includes a `PUBLISH.md` with the next steps.

## Limits to know before you plan

A published website runs as one server with its data in files, which suits small sites. No payment company's plug-in is included. High Native does not host your site.
