# Cookbook

Complete programs that answer "How do I…?". Copy one, save it as a `.hn` file and run it with `hn file.hn`.

## How do I make a menu that repeats until the user quits?

Tags: terminal, basics

```hn
set items = [];
repeat {
    set choice = ask_choice("What now?", from: ["add", "list", "quit"]);
    if (choice is "add") {
        set item = ask("Item?", at_least: 1);
        add(item, to: items);
    } or_if (choice is "list") {
        for_each item in items { show("{position}. {item}"); }
    } otherwise {
        stop;
    }
}
set total = count(items);
show("You added {total}.");
```

## How do I keep a to-do list that survives a restart?

Tags: terminal, saving

```hn
keep tasks = [];
set job = ask("New task (leave empty to skip)?");
if (job is_not "") { add(job, to: tasks); }
for_each task in tasks { show("{position}. {task}"); }
```

## How do I keep asking until the answer is valid?

Tags: terminal, errors

```hn
define ask_age {
    repeat {
        set given = ask_whole_number("Age?");
        if (given is_at_least 0 and given is_at_most 130) { answer: given; }
        show("That is not an age.");
    }
}
set age = ask_age();
show("You are {age}.");
```

## How do I total a bill with money and a discount?

Tags: money, lists

```hn
set basket = {"rice": $12, "oil": $7.50, "salt": $1};
set total = $0;
for_each name in basket {
    set price = basket[name];
    show("{name}: {price}");
    add(price, to: total);
}
if (total is_more_than $15) { set total = total * 0.9; }
show("To pay: {total}");
```

## How do I count how often each word appears?

Tags: text, maps

```hn
set text = "the cat saw the dog and the dog ran";
set counts = {};
for_each word in split_text(text, by: " ") {
    if (counts[word] is nothing) { set counts[word] = 0; }
    set counts[word] = counts[word] + 1;
}
define how_often using (word) { answer: counts[word]; }
set ranked = sort_by(keys_of(counts), by: how_often);
reverse(ranked);
for_each word in first_items(ranked, count: 3) {
    set n = counts[word];
    show("{word}: {n}");
}
```

## How do I model objects that share behaviour?

Tags: things, errors

```hn
thing Account using (owner, balance = $0) {
    define pay_in using (amount) { add(amount, to: this.balance); }
    define take_out using (amount) {
        if (amount is_more_than this.balance) { fail("Not enough money", kind: "funds"); }
        set this.balance = this.balance - amount;
    }
}
thing Savings from Account using (rate = 0.05) {
    define add_interest { set this.balance = this.balance + this.balance * this.rate; }
}

set mine = Savings("Ada");
mine.pay_in($200);
mine.add_interest();
try {
    mine.take_out($500);
} if_it_fails ("funds") {
    set why = problem_message();
    show(why);
}
set left = mine.balance;
show("Balance: {left}");
```

## How do I read and write a CSV file?

Tags: files, data

```hn
write_csv("stock.csv", rows: [["item", "qty"], ["pen", 4], ["book", 0]]);
set rows = read_csv("stock.csv");
for_each row in rows { show(row); }
```

## How do I use a database?

Tags: data, database

```hn
run_sql("shop.db", command: "create table if not exists stock (name text, qty integer)");
run_sql("shop.db", command: "insert into stock values (?, ?)", values: ["pen", 4]);
set rows = run_sql("shop.db", command: "select name, qty from stock where qty > ?", values: [0]);
for_each row in rows {
    set name = row["name"];
    set qty = row["qty"];
    show("{name}: {qty}");
}
```

## How do I call a web API and read the JSON?

Tags: internet, errors

```hn
try {
    set reply = get_web("https://api.github.com/repos/Md-nexus/natural-language-programming");
    set data = from_json(reply);
    set stars = data["stargazers_count"];
    show("Stars: {stars}");
} if_it_fails ("web") {
    show("I could not reach the internet.");
}
```

## How do I test my own actions?

Tags: testing

```hn
define with_tax using (price, rate = 0.075) { answer: price + price * rate; }

define test_with_tax {
    set got = with_tax($100);
    check_that(got is $107.50, message: "tax is wrong");
}
set shown = with_tax($20);
show(shown);
```

## How do I make a desktop window that responds to clicks?

Tags: desktop, game

```hn
set score = 0;

window_open("Click the dot", width: 400, height: 300);
window_on_click(clicked);
draw_dot();
window_show();

define draw_dot {
    window_clear();
    set x = random_number(30, to: 370);
    set y = random_number(30, to: 270);
    window_circle(x, y: y, radius: 20, colour: "red");
    window_text("Score: {score}", x: 40, y: 15);
}

define clicked using (x, y) {
    set outside score = score + 1;
    draw_dot();
}
```

## How do I build a guest book website?

Tags: website, saving, forms

```hn
theme("forest");
keep guests = [];

page home {
    heading("Guest book");
    form_area {
        set who = text_box("Your name", at_most: 40);
        set words = long_text_box("Message", at_most: 300);
        button("Sign") {
            add({"who": who, "words": words}, to: guests);
        }
    }
    for_each entry in guests {
        card {
            set who = entry["who"];
            set words = entry["words"];
            subheading(who);
            show(words);
        }
    }
}
```

## How do I search and filter a table on a website?

Tags: website, search, table

```hn
set products = [["Pen", $1], ["Notebook", $3], ["Bag", $25]];

keep_for_visitor wanted = "";    // boxes start fresh after a click, so remember the search

page home {
    heading("Products");
    set typed = search_box("Search", optional: yes, start: "");
    button("Search") { set outside wanted = typed; }
    set found = [];
    for_each row in products {
        set name = lowercase(row[1]);
        if (name contains lowercase(wanted)) { add(row, to: found); }
    }
    table(found, headings: ["Name", "Price"]);
}
```

## How do I add accounts and private notes?

Tags: website, accounts

```hn
keep notes = {};

page home {
    set me = signed_in_name();
    if (me is nothing) {
        set name = text_box("Name");
        set secret = password_box("Password, 8 or more characters");
        button("Create account") {
            set made = sign_up(name, password: secret);
            if (not made) { show("That name is taken."); }
        }
        button("Sign in") {
            set ok = sign_in(name, password: secret);
            if (not ok) { show("Wrong name or password."); }
        }
    } otherwise {
        heading("Notes for {me}");
        if (notes[me] is nothing) { set outside notes[me] = []; }
        set note = text_box("New note", optional: yes, start: "");
        button("Save") {
            if (note is_not "") { add(note, to: notes[me]); }
        }
        bullet_list(notes[me]);
        button("Sign out") { sign_out(); }
    }
}
```

## How do I build a shop with a basket and a page per product?

Tags: website, shop

```hn
theme("sunset");
set prices = {"Tea": $2, "Coffee": $3, "Cake": $4};
keep_for_visitor basket = [];

page home {
    top_menu { link("Shop", to: home); link("Basket", to: my_basket); }
    heading("Shop");
    columns {
        for_each name in prices {
            card { subheading(name); link("View", to: item(name)); }
        }
    }
}

page item using (name) {
    if (prices[name] is nothing) {
        show("No such product.");
    } otherwise {
        set price = prices[name];
        heading(name);
        show(price);
        button("Add to basket") { add(name, to: basket); go_to(my_basket); }
    }
    link("Back", to: home);
}

page my_basket {
    heading("Your basket");
    set total = $0;
    for_each name in basket { add(prices[name], to: total); }
    bullet_list(basket);
    show("Total: {total}");
    button("Empty basket") { set outside basket = []; }
    link("Keep shopping", to: home);
}
```

## How do I take a payment?

Tags: website, payments

Set `HN_PAYMENTS=test` to try it without money.

```hn
keep paid_references = [];

page home {
    set reference = address_value("reference");
    if (reference is nothing) {
        set email = email_box("Email");
        button("Pay 5000") { start_payment(5000, currency: "NGN", email: email); }
    } otherwise {
        button("Confirm my payment") {
            set paid = take_payment(reference);
            if (paid is 5000) {
                add(reference, to: paid_references);
                show("Thank you.");
            } otherwise {
                show("I can't see that payment.");
            }
        }
    }
}
```

## How do I take bookings without double-booking a day?

Tags: website, dates, forms

```hn
keep booked = [];

page home {
    heading("Book a day");
    set who = text_box("Name");
    set day = date_box("Day");
    button("Book") {
        if (day is_less_than today) {
            show("Pick a day from today on.");
        } or_if (booked contains day) {
            show("That day is taken.");
        } otherwise {
            add(day, to: booked);
            show("Booked for {who}.");
        }
    }
}
```

## How do I make a quiz with a score?

Tags: website, game

```hn
set questions = {"Capital of Nigeria?": "Abuja", "2 + 3 * 2?": "8"};

page home {
    heading("Quiz");
    set score = 0;
    for_each question in questions {
        set given = text_box(question, optional: yes, start: "");
        set right = lowercase(questions[question]);
        if (lowercase(trim_spaces(given)) is right) { add(1, to: score); }
    }
    button("Mark") {
        set total = count(questions);
        show("{score} of {total}");
    }
}
```

## How do I add animation, hover effects and dark mode?

Tags: website, styling

```hn
page home {
    heading("Hello");
    card { show("Point at the button."); button("Go", style_name: "go") { show("Gone."); } }
}

movement wiggle {
    start { rotate: "0deg"; }
    halfway { rotate: "3deg"; }
    end { rotate: "0deg"; }
}
style heading { gradient: "orange to pink"; appear: "rise"; size: "24 to 48"; }
style go { background: "black"; colour: "white"; smooth: "yes"; }
style go pointed_at { move: "wiggle"; lasting: 1; }
style page in_dark_mode { background: "#111"; colour: "#eee"; }
style columns on_phones { space_inside: 4; }
```

## How do I show something in 3D?

Tags: website, 3d

```hn
page home {
    set shapes = [
        box_shape(0, y: 1, z: 0, width: 4, height: 1, depth: 2, colour: "red"),
        wheel_shape(-1.3, y: 0.5, z: 1.1, radius: 0.5, width: 0.3),
        wheel_shape(1.3, y: 0.5, z: 1.1, radius: 0.5, width: 0.3),
        wheel_shape(-1.3, y: 0.5, z: -1.1, radius: 0.5, width: 0.3),
        wheel_shape(1.3, y: 0.5, z: -1.1, radius: 0.5, width: 0.3)
    ];
    heading("Drag to spin");
    show_3d(shapes, description: "A small red car");
}
```
