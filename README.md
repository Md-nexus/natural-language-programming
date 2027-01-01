<p align="center">
  <img src="assets/images/banner.png" alt="HighNative" width="460">
</p>

<p align="center"><b>A programming language you can read before you learn it.</b></p>

<p align="center"><a href="https://highnative.pages.dev"><b>Website</b></a> · <a href="https://highnative.pages.dev/playground/"><b>Try it in your browser</b></a> · <a href="https://highnative.pages.dev/download.html"><b>Download</b></a></p>

<p align="center">
  <img src="https://img.shields.io/badge/stage-command--line%20MVP-009E73" alt="Stage: command-line MVP">
  <img src="https://img.shields.io/badge/files-.hn-0072B2" alt="Files: .hn">
  <img src="https://img.shields.io/badge/built%20with-Python-D55E00" alt="Built with Python">
</p>

---

High Native is for people who have ideas for software but have never written code. It reads close to how we speak, but keeps the structure of real code. It is not plain English.

<p align="center">
  <img src="assets/images/example.svg" alt="A High Native program that takes a coffee shop order" width="680">
</p>

Colours show what each word is: **blue** for keywords, **orange** for actions, **pink** for names and values, **black** for punctuation. The palette is chosen to work for colour-blind readers.

## Built with High Native

### Vanta, a car maker's website

A blueprint that assembles as you scroll, three models, a studio where visitors edit each one, a dealer finder and a phone menu. The site is one file, [car.hn](examples/car.hn), with no HTML, CSS or JavaScript written by hand. High Native turns it into a web page and draws the 3D shapes with its own WebGL code (no Three.js).

<p align="center">
  <img src="docs/images/vanta_scroll.gif" alt="A car blueprint coming together as the page scrolls" width="720">
</p>
<p align="center">
  <img src="docs/images/vanta_studio.gif" alt="The studio changing model, paint and extras" width="720">
</p>

**[See it live](https://high-native.vercel.app)**: the whole site, studio included, running this same file. Or run it on your own computer:

```sh
hn examples/car.hn
```

**[Build your own car website, step by step](docs/BUILD_A_CAR_SITE.md)**

### Corner Market, a shop till

Sales, receipts, stock warnings, a bulk discount, records kept between runs and its own tests, in [market.hn](examples/market.hn) and [market_rules.hn](examples/market_rules.hn).

<p align="center">
  <img src="docs/images/market.png" alt="A sale, a receipt and a report in the terminal" width="560">
</p>

```sh
hn examples/market.hn
```

**[Build your own shop till, step by step](docs/BUILD_A_MARKET.md)**

## Learn it

- [Learn High Native](docs/LEARN.md): from nothing to your own programs and websites
- [Action reference](docs/REFERENCE.md)
- [Building real things](docs/ADVANCED.md): how bigger programs and websites behave
- [Cookbook](docs/COOKBOOK.md): complete programs to copy
- [Guide for AI models](docs/AI.md): give this one file to any AI and ask it to build something

## Try it

**[Try it in your browser](https://highnative.pages.dev/playground/)**, with nothing to install. Or [download it](https://highnative.pages.dev/download.html).

### Install it

Linux and macOS:

```sh
curl -fsSL https://highnative.pages.dev/install.sh | sh
```

Windows (PowerShell):

```powershell
irm https://highnative.pages.dev/install.ps1 | iex
```

There is nothing to install first. Open a new terminal and `hn` is ready, and double-clicking a `.hn` file runs it. A program can do anything on your computer, so only open ones you trust.

### Use it

| Command | What it does |
| --- | --- |
| `hn` | A shell: type High Native and see it run at once |
| `hn --edit` | An editor in your browser that only this computer can reach |
| `hn program.hn` | Runs the program |
| `hn program.hn --check` | Looks for mistakes without running |
| `hn program.hn --test` | Runs the program's tests |

The shell and the editor colour the code. Tab finishes a word, and a word such as `if` shows its whole shape. The browser editor and playground also suggest as you type, in a list with grey text: arrows choose, Tab or Enter takes, Esc hides, Ctrl+Space asks. In the editor, mixing `and` with `or` in a condition asks which you mean.

### In a browser

The [playground](https://highnative.pages.dev/playground/) runs High Native inside the page. Websites written in High Native do not run there yet.

## What it does today

- **Plain-English mistakes.** Type `sho` and it asks: *Did you mean "show"?*
- **Input that checks itself.** `ask_number("How many?", at_least: 1);` keeps asking until the answer fits.
- **Remembering.** `keep tasks = [];` is still there the next time you run the program.
- **Money and dates.** `$3` and `today + 3 days` work as written.

```mermaid
flowchart LR
    A[your program.hn] --> B[check for mistakes] --> C[translate to Python] --> D[run]
    B --> E[plain-English explanation]
```

## Examples

- [Vanta car website](examples/car.hn): 3D, a studio and several pages ([lesson](docs/BUILD_A_CAR_SITE.md))
- [Corner Market](examples/market.hn): a till with its own tests ([lesson](docs/BUILD_A_MARKET.md))
- [Coffee shop](examples/coffee_shop.hn): menus, money and questions
- [To-do list](examples/todo.hn): remembering things between runs
- [Login](examples/login.hn): protected passwords
- [Greeting](examples/greet.hn): remembering your name
- [Café website](examples/cafe.hn): pages, links and a guest book ([how websites work](docs/WEBSITES.md))

## Roadmap

| Stage | What arrives |
| --- | --- |
| **MVP** (done) | Command-line runner and plain-English errors |
| **Release 1** | Installer, colour coding, websites, simple apps, built-in libraries |
| **Release 2** | Industry-standard apps, sharing libraries, a writing helper |
| **Release 3** | Shared data, compiling for speed |
| **After** | A Semantic Development Environment |

## Icons

<img src="highnative/icons/file.svg" alt=".hn file icon" width="96" align="left">

`python3 hn.py --setup` also gives `.hn` files their icon. On Linux, programs get a prompt mark and websites (files with a line starting `page `) get a globe. On Linux a website opens in the browser with no terminal, and stops about five minutes after you close its tabs. Windows and macOS choose icons by file ending, so every `.hn` file looks the same there.

<br clear="left">

## Read more

[The story behind it](docs/STORY.md) · [Rulebook](docs/RULEBOOK.md) · [Grammar](docs/GRAMMAR.md)

## Licence

High Native is [source-available](LICENSE), not open source. You may use it, including for commercial work, and what you make is yours. You may not repackage or sell High Native itself. Contributions are under the [contributor agreement](CLA.md).
