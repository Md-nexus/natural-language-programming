# Grammar, draft 0.1

The exact definition of what counts as a valid High Native program. The machine-readable version is [grammar.lark](../highnative/grammar.lark), written for the Lark parser library (Python), so the MVP can use it directly. It needs `regex=True` for currency symbols.

The meaning of each construct is in [RULEBOOK.md](RULEBOOK.md). Where the two disagree, the rulebook wins and the grammar is fixed.

## Shape of a program

| Piece | Form |
| --- | --- |
| Program | `get` lines, actions and instructions |
| Block | `{` instructions `}`, with no `;` after |
| Set | `set [outside] name [[key]] = value;` |
| Keep | `keep name = value [, was: old_name];` |
| Call | `name([first], label: value, ...);` |
| If | `if (value) { } or_if (value) { } otherwise { }` |
| Repeat | `repeat { }` or `repeat count times { }` |
| For each | `for_each name in value { }` |
| Try | `try { } if_it_fails { }` |
| Stop, answer | `stop;` and `answer: value;` |
| Action | `define name [using (a, b)] { }` |
| Other files | `get [name] from file;` |

## Order of working out, tightest first

1. `( )`, calls, `[key]`, `.field`
2. A unit after a value: `5 days`
3. Minus sign: `-x`
4. `*` `/`
5. `+` `-`
6. `is`, `is_not`, `is_more_than`, `is_less_than`, `is_at_least`, `is_at_most`, `contains` (one per comparison)
7. `not`
8. `and` or `or`, never both without parentheses

`days`, `weeks`, `months` and `years` are only special straight after a value, so they can still be used as names.

## Checked after reading, not by the grammar

- `stop` only inside `repeat`; `answer:` only inside an action.
- Names exist before use, and keep one kind of value.
- Names inside `{ }` in text exist.
- Labels match the action being called.
- Amounts such as `KSh500` belong to a declared currency.

## Choices made while writing this (agreed)

1. `define` and `get` lines go at the top level, not inside blocks.
2. `get` takes one name per line.
3. A quotation mark inside text is written `\"`.
4. The first input of a call may be labelled: `random_number(from: 1, to: 6)`.
5. A repeat count is a number, a name, or a calculation in parentheses.
6. Comparisons do not chain: `1 is_less_than x is_less_than 5` is an error.
7. Only a call can stand on its own as an instruction.
8. Once a letter currency such as `KSh` is declared, `KSh500` is money, not a name.

## Not covered yet

- `contains` on maps.

## Websites

`page name { }` sits at the top level. `section name { }` and `button(label) { }` sit inside a page. `page`, `section` and `button` can't be used as names. See [WEBSITES.md](WEBSITES.md).
