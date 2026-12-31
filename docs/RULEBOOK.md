# Rulebook, draft 0.1

The exact grammar is in [GRAMMAR.md](GRAMMAR.md).

Status: draft. These rules were agreed on 28 December 2026. None is frozen until tested on non-programmers.

## Lines and blocks

1. One instruction per line, ending in `;`.
2. Blocks go inside `{ }` and take no `;` after them.
3. `//` starts a comment.

## Values

4. Text goes in quotes. Lists use `[ ]`. Maps use `{ key: value }`.
5. A number with a currency symbol (`$3`) is money. Any symbol in Unicode's currency category counts (`$`, `€`, `£`, `₦` and so on).
6. Declare a letter-based currency with `make_currency("KSh");`, then write `KSh500`.
7. `.price` on money gives that money. On a thing holding one money value, it gives that value. With more than one, the field must be named.
8. Money is exact (no floating-point rounding). Money times a number is money. Adding money to a plain number, or mixing currencies, is an error.

56. `yes` and `no` can be written directly: `set finished = no;`

57. Program files end in `.hn`.
58. Lists count from 1, like `position`: `tasks[1]` is the first task.
59. `keep` goes at the top of a program, outside any `{ }`.
60. `get` brings in actions only, not the other file's values.
61. Money is stored exactly and shown to two decimal places.
62. `for_each` over a map goes through its keys.

## Names

9. `set name = ...;` gives the name whatever follows.
10. `set` (or `keep`) is required the first time a name is created, including an empty table: `set password_for = {};`. Using a name that was never created is an error.
11. `set` also changes an existing name or map entry: `set total = 0;`
12. A name created inside your own action stays inside it, and the outside cannot reach it.
13. An action can change entries of an outside list or map. To replace an outside value, write `set outside total = 0;`. Without `outside`, using `set` on a name that exists outside is an error.
14. Names follow Python: letters, numbers and underscores, not starting with a number. No spaces. `total` and `Total` differ. Keywords cannot be used as names.
15. Name maps so a lookup reads aloud: `password_for[username]`.
16. Types are worked out, not written. `ask` gives text and `ask_number` gives a number, so `set number x` is not needed. A name keeps the same kind of value: `set age = 5;` followed by `set age = "five";` is an error.

## Saving

17. `keep tasks = [];` creates a name that is remembered after the program ends.
18. The starting value is used only the very first time. Later runs load what was saved, and say so on screen.
19. Changes made with `set`, `add` or `remove` are saved automatically. To empty it on purpose: `set tasks = [];`
20. Changing the starting value in the code does not overwrite what was saved.
21. To rename a kept value without losing it: `keep attempts = 3, was: tries;`
22. This is for one computer. Data shared between computers is not designed yet.

## Working things out

23. Maths follows Python: `+ - * /`, parentheses and the usual order. `7 / 2` is `3.5`.
24. Names in `{ }` inside text are replaced by their values: `"Thank you, {name}!"`. To show a brace itself, write it twice: `{{`.
25. `+` adds numbers or joins text to text. Mixing text and a number is an error.
26. `is` checks for an exact match. Capital letters count.
27. Looking up a missing key gives `nothing`. An empty answer is `""`, not `nothing`.

## Comparing and combining

28. Compare with `is`, `is_not`, `is_more_than`, `is_less_than`, `is_at_least`, `is_at_most`.
29. Combine with `and`, `or`, `not`.
30. Mixing `and` with `or` needs parentheses to show what belongs together.

```
set age = ask_number("How old are you?", at_least: 0);
set has_ticket = confirm("Do you have a ticket?");
set is_staff = confirm("Do you work here?");

if ((age is_at_least 18 and has_ticket) or is_staff) {
    show("Come in.");
} otherwise {
    show("Sorry, you can't come in.");
}
```

## Actions

31. Actions take parentheses. The first input may be bare; later inputs are labelled: `add(task, to: tasks);`
32. `define name { }` makes a new action. The braces hold its definition. Run it with `name();`.
33. `using` lists what an action needs: `define order_total using (item, quantity) { }`.
34. `answer:` gives what comes out of an action. An action that only does things has none. `answer:` ends the action.

```
define order_total using (item, quantity) {
    answer: menu[item].price * quantity;
}

set total = order_total("coffee", quantity: 2);
```

| Action | What it does |
| --- | --- |
| `show(x)` | Displays x |
| `make_currency(letters)` | Declares a currency written in letters |
| `ask(question)` | Gives the typed text |
| `ask_number(question)` | Asks until a valid number is typed. Limits: `at_least:`, `at_most:` |
| `ask_choice(question, from: x)` | Gives one item of a list, or one key of a map |
| `ask_secret(question)` | Like `ask`, with typing hidden |
| `confirm(question)` | Gives yes or no |
| `add(x, to: y)` | Appends to a list, or increases a number |
| `remove(x, from: y)` | Removes the first match from a list |
| `protect(password)` | Gives a form that is safe to store |
| `matches(password, against: saved)` | Checks a password against a protected one; `nothing` never matches |
| `lowercase(text)` | Gives the text in small letters |
| `trim_spaces(text)` | Gives the text without spaces at either end |
| `ask_whole_number(question)` | Like `ask_number`, but refuses fractions such as 2.5 |
| `count(x)` | Gives the number of items in a list or map |
| `count_characters(text)` | Gives the number of characters, spaces included |
| `sort_a_to_z(list)`, `sort_z_to_a(list)` | Puts a list of text in order |
| `sort_low_to_high(list)`, `sort_high_to_low(list)` | Puts a list of numbers in order |
| `end_program()` | Ends the whole program |
| `random_number(from: 1, to: 6)` | Gives a whole number; both ends can come up |
| `random_choice(list)` | Gives one item of a list, or one key of a map; `nothing` if it is empty |

51. On `ask`, `at_least:` and `at_most:` limit the length of the answer.
52. `remove` also works on maps: `remove("tea", from: menu);`
53. `x contains y` is true when a list has that item, or text has that piece of text.
54. Sorting changes the list itself. Sorting the wrong kind of value is an error.

35. `ask_choice` with nothing to choose from says so and gives `nothing`. Removing `nothing` does nothing.

## Decisions and repeating

36. `if (...) { } or_if (...) { } otherwise { }`
37. `repeat { }` runs until `stop`.
38. `stop` leaves the nearest loop: `repeat`, `while` or `for_each`. Outside a loop it is an error.

39. `for_each task in tasks { }` runs the block once for every item. The line itself creates `task`, so it needs no `set`. It exists only inside the loop and changes nothing outside, even if the name is already used.
40. Inside `for_each`, `position` is the number of the current item, starting at 1. It is never declared or added to, and does not exist outside the loop. In nested loops it means the inner one.

```
set tasks = ["buy milk", "call Ada"];

for_each task in tasks {
    show("{position}. {task}");
}
```

46. `repeat 3 times { }` runs the block three times. It does the counting itself, and `stop` can leave it early.

## Dates

47. `today`, `tomorrow` and `yesterday` are dates built into the language.
48. Date maths always names the unit: `today + 5 days`, `tomorrow + 2 weeks`, `today + 1 month`, `today - 1 year`. A bare `today + 3` is an error. `now` gives the current date and time. Write a specific date as `date("5 March 2027")`, with the month as a word.
49. Results are always real calendar dates. Adding days past the end of a month carries into the next: 28 February 2027 `+ 5 days` is 5 March 2027. Adding months or years to a day that does not exist in the result gives that month's last day: 31 January 2027 `+ 1 month` is 28 February 2027.

## Other files

55. `get checkout from actions;` brings one action in from another file. `get from actions;` brings in all of them. File and library names take no quotation marks and follow rule 14. Built-ins need no `get`.

## When something fails while running

50. By default the program stops with a plain message. To handle it yourself, use `try` and `if_it_fails`.

```
try {
    set total = menu[item].price * quantity;    // fails if item is not on the menu
    show("That is {total}.");
} if_it_fails {
    show("Sorry, we can't price that.");
}
```

## Error messages

41. Say which line, show it and point at the spot.
42. Use everyday words, not terms like "undefined identifier".
43. Suggest a fix, but never apply it without asking.
44. Check the whole program for such mistakes before running. An unwritten part only warns, and stops the program if reached. Kinds of value are checked where they are certain; a comparison that can never change its answer only warns.
45. "Did you mean" picks the closest spelling among known names, keywords and actions (letters added, removed, changed or swapped). Allow fewer changes for short words, show ties, and suggest nothing if no word is near.

```
Line 5: I don't know what "totl" is.

    show("That is {totl}");
                   ^^^^

Did you mean "total" (created on line 3)?
```

## Words we use

- **Keywords:** built into the language (`set`, `keep`, `if`, `repeat`, `times`, `stop`, `try`, `if_it_fails`, `today`, `tomorrow`, `yesterday`, `now`, `get`, `from`, `contains`, `define`, `using`, `answer`, `for_each`, `in`, `position`, `outside`, `was`, `or_if`, `otherwise`, `nothing`, `yes`, `no`, `is`, `is_not`, `is_more_than`, `is_less_than`, `is_at_least`, `is_at_most`, `and`, `or`, `not`).
- **Actions:** do a job and take parentheses (`show`, `ask`).
- **Variables and values:** the name, and what it holds.

Editors should colour these differently and offer tooltips. Code must still make sense in plain black and white.

Built-in words made of several words are joined by underscores. Your own names may use underscores too, so colour is what tells them apart.

## Writing helper

Comes before the repository goes public, in its own editor or interactive prompt.

- Typing a keyword inserts its whole shape (brackets, braces and so on) and puts the cursor where writing continues. Typing `if` gives `if () { }` with the cursor between the parentheses.
- It inserts fixed shapes and does not guess punctuation in free typing.
- Inside `for_each`, typing `show` also fills in the numbered line, with a comment explaining it:

```
show("{position}. {task}");    // position is the item's number. For no number, write show(task);
```

- When `and` is mixed with `or`, it asks which grouping is meant, showing both in plain words, then adds the parentheses. It never picks one by itself.
- Typing a `keep` line adds a comment explaining that the starting value is used only the first time.
- The language works without it, so other editors and AI models can write it too.

## Not designed yet

- A public list of libraries to search

## Sharing and installing libraries

A library is a folder or Git repository named after its main file: `greetings/greetings.hn`. To share it, give someone the folder or publish the repository.

```
python3 -m highnative --install https://github.com/someone/greetings
```

This puts it in `hn_libraries/` in the folder you are in; run it from your program's folder, then write `get from greetings;`. A library can do anything your own program can, so only install ones you trust.

## Testing

Name an action `test_something`, use `check_that` inside it, and run `./hn --test program.hn`. The rest of the program runs first. Tests start with fresh saved values and leave your real ones alone; files they write are real.
- Data shared between computers

## Loops

- `while (condition) { }` repeats for as long as the condition is yes.
- `stop;` leaves the nearest loop: `repeat`, `while` or `for_each`.
- `skip;` goes straight to the next turn of the nearest loop.

## The toolkit

The first input can be written bare. Later ones are named, such as `write_file("a.txt", text: "hi");`.

| Action | What it does |
| --- | --- |
| `remainder(7, by: 3)` | What is left after dividing |
| `round_number(x, places: 2)` | Rounds; `round_down` and `round_up` too |
| `absolute(x)`, `square_root(x)`, `power(x, to: 2)` | More maths |
| `sum_of(list)`, `largest(list)`, `smallest(list)` | Totals and extremes |
| `uppercase(text)`, `capitalise(text)` | Changes letters |
| `split_text(text, by: \" \")`, `join_text(list, by: \" \")` | Text to list and back |
| `replace_text(text, find: a, with: b)` | Swaps one piece of text for another |
| `starts_with(text, start: a)`, `ends_with(text, end: b)` | Yes or no |
| `to_number(text)`, `to_text(value)` | Changes the kind of value |
| `numbers(from: 1, to: 10)` | A list of whole numbers |
| `part_of(list, from: 2, to: 4)` | A slice; places count from 1 |
| `position_of(item, in: list)` | Where it is, or `nothing` |
| `reverse(list)`, `copy_of(list)`, `keys_of(map)`, `values_of(map)` | Lists and maps |
| `read_file(name)`, `write_file(name, text: t)`, `add_to_file(name, text: t)`, `file_exists(name)` | Files in your program's folder. Only .txt, .csv, .json, .md and .log can be written |
| `to_json(value)`, `from_json(text)` | Data as text and back |
| `get_web(address)`, `send_web(address, data: d)` | Talks to a web service. `headers:` is optional |
| `wait(seconds)`, `fail(message)` | Pauses, or reports a problem |
| `problem_message()` | Inside `if_it_fails`, what went wrong |\n
## Inputs and answers

```
define greet using (name, greeting = "Hello") { answer: "{greeting}, {name}"; }
define smallest_and_largest using (items) { answer: smallest(items), largest(items); }
set low, high = smallest_and_largest([3, 9, 2]);
```

Inputs with a starting value go after the others.

## Your own kinds of thing

```
thing Car using (make, colour = "red") {
    define paint using (new_colour) { set this.colour = new_colour; }
}
set car = Car("BMW");
car.paint("blue");
show(car.colour);
```

Inside its actions, `this` is the thing itself.

## Patterns, times, programs, databases, doing things together

| Write | What it does |
| --- | --- |
| `find_pattern(t, pattern: "[0-9]+")`, `has_pattern`, `replace_pattern(t, pattern: p, with: n)` | Python's patterns. Write a `{` in one as `{{` |
| `time_in("Africa/Lagos")`, `make_time("2027-01-05 14:30", zone: z)`, `in_zone(t, zone: z)` | Times in a time zone |
| `now + 2 hours`, `t.hour`, `t.weekday` | Time of day, and parts of a date |
| `run_program("git", inputs: ["status"])` | Runs another program and gives what it printed |
| `program_inputs()` | What was typed after your program's name |
| `run_sql("shop.db", command: c, values: [v])` | A database. Put `?` in the command where each value goes, never `{ }` |
| `together { set a = get_web(x); set b = get_web(y); }` | Runs the lines at the same time |

## A thing built on another thing

```
thing Van from Car using (load = 0) { }
```

A `Van` has everything a `Car` has, plus its own inputs and actions. An action with the same name replaces the one from `Car`.

## More actions

| Write | What it does |
| --- | --- |
| `format_number(x, places: 2)`, `pad_text(t, to: 10)`, `lines_of(t)` | Text from numbers, fixed width, one item per line |
| `insert_item(list, place: 2, item: x)`, `remove_at(list, place: 2)`, `unique_items(list)` | More list work. `remove_at` answers what it removed |
| `whole_divide(7, by: 2)` | Division without the remainder |
| `list_files()`, `delete_file(name)`, `read_csv(name)`, `write_csv(name, rows: r)` | Files |
| `environment_value("HOME")` | A setting of the computer, or `nothing` |

## Actions held in a name, and one-line actions

```
define double using (n) { answer: n * 2; }
set f = double;                 // no parentheses: the action itself
show(f(4));                     // inputs go in order, without names
set tens = change_each([1, 2], with: using (x): x * 10);
```

| Write | What it gives |
| --- | --- |
| `using (x): x * 2` | A one-line action |
| `change_each(list, with: a)` | A list with the action applied to each item |
| `keep_only(list, where: a)`, `find_first(list, where: a)` | The items, or first item, the action says yes to |
| `combine(list, with: using (total, x): total + x, start: 0)` | One value made from all the items |
| `sort_by(list, by: a)` | A new list in the order of what the action answers |

## Values given one at a time

`give:` hands out a value and carries on when the next is wanted. Go through them with `for_each`, or take some with `first_items(x, count: 5)`. An action with `give:` has no `answer:`.

## Sets and fixed groups

| Write | What it does |
| --- | --- |
| `unique_set([1, 2, 2])` | Each item once. Use `add`, `remove`, `count`, `contains`, `for_each` |
| `items_in_both(a, second: b)`, `items_in_either(a, second: b)`, `items_only_in(a, without: b)` | Compare sets |
| `fixed_group([1, 2])` | A group that can't be changed. Read it with `g[1]` |

## Changing things inside things

`set grid[2][1] = 9;`, `set car.tags[1] = "red";`, `set shop.owner.name = "Ada";`

## Text over several lines

Put three quotes before and after. Names in `{ }` still work.

## Kinds of problem, and cleaning up

```
try {
    fail("None left", kind: "stock");
} if_it_fails ("stock") {
    show("We will restock.");
} if_it_fails {
    show(problem_message());
} afterwards {
    show("This always runs.");
}
```

The language's own kinds are `"maths"`, `"file"`, `"web"`, `"database"`, `"check"` and `"other"`. `problem_kind()` says which it was.

## More helpers

| Write | What it does |
| --- | --- |
| `check_that(condition, message: m)` | Reports a problem if the condition is no |
| `logarithm(x, base: 10)`, `sine(degrees)`, `cosine`, `tangent`, `pi()` | More maths |
| `bits_and(a, with: b)`, `bits_or`, `bits_one_only`, `shift_left(a, by: 2)`, `shift_right` | Work on the bits of whole numbers |
| `merge_maps(a, with: b)`, `pair_up(a, with: b)`, `count_of(item, in: x)`, `is_number(text)` | Maps, pairs, counting, checking |
| `make_folder(name)`, `list_files(inside: name)` | Folders inside your program's folder |
