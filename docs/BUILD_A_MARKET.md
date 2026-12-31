# Build a shop till

[market.hn](../examples/market.hn) and [market_rules.hn](../examples/market_rules.hn) make a small shop's till and stock book. It sells, warns about low stock, gives a bulk discount, remembers everything between runs and tests itself. It is written only in High Native.

![A sale and a report in the terminal](images/market.png)

Run it with `./hn examples/market.hn`. Test its rules with `./hn examples/market_rules.hn --test`.

Build your own in five steps. Save each block as `myshop.hn`.

## 1. Shelves

A map holds each item with its price and amount. `keep` remembers it between runs.

```hn
keep shelves = {"Rice": {"price": $12, "amount": 20}, "Milk": {"price": $3, "amount": 6}};

for_each item in shelves {
    set price = shelves[item]["price"];
    set amount = shelves[item]["amount"];
    show("{item}: {price}, {amount} left");
}
```

## 2. Selling

`ask_choice` and `ask_whole_number` keep asking until the answer fits.

```hn
keep shelves = {"Rice": {"price": $12, "amount": 20}, "Milk": {"price": $3, "amount": 6}};

set item = ask_choice("What are they buying?", from: shelves);
set quantity = ask_whole_number("How many?", at_least: 1);
set have = shelves[item]["amount"];
if (quantity is_more_than have) {
    show("There are only {have}.");
} otherwise {
    set shelves[item]["amount"] = have - quantity;
    set total = shelves[item]["price"] * quantity;
    show("That is {total}.");
}
```

## 3. Your own kinds of thing

A `thing` groups values with the actions that use them. `from` builds a new kind on an old one.

```hn
thing Line using (item, quantity, price) {
    define cost { answer: this.price * this.quantity; }
}
thing BulkLine from Line {
    define cost { answer: this.price * this.quantity * 0.9; }
}

set small = Line("Rice", quantity: 2, price: $12);
set large = BulkLine("Rice", quantity: 10, price: $12);
set first = small.cost();
set second = large.cost();
show("{first} and {second}");
```

## 4. Test your rules

Actions whose names start with `test_` run with `./hn myshop.hn --test`.

```hn
define take using (have, quantity) {
    if (quantity is_more_than have) { fail("Not enough.", kind: "stock"); }
    answer: have - quantity;
}

define test_cannot_oversell {
    set refused = no;
    try { set left = take(1, quantity: 2); }
    if_it_fails ("stock") { set refused = yes; }
    check_that(refused);
}
```

## 5. Split the rules from the menu

`--test` stops the program at its first question and then runs the tests, so keep anything the tests need apart from the menu. Put your things, rules and tests in `myshop_rules.hn`, and start `myshop.hn` with:

```text
get from myshop_rules;
```

Then write the menu loop as in [market.hn](../examples/market.hn).

**Try next:** add a `Close the day` choice, a way to add a new item, or a report of the best seller.
