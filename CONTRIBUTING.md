# Contributing to High Native

High Native is for people who have never written code. Reports from them are as useful as code.

## Report a problem

Open an issue and include the smallest program that shows the problem, what you expected, and what happened. Remove passwords, keys and other people's details first. Security problems go through [SECURITY.md](SECURITY.md), not a public issue.

Before a change can be merged, you need to agree to the [contributor agreement](CLA.md) by ticking the box in your pull request. High Native is [source-available](LICENSE), not open source.

## Change the code

You need Python 3.10 or newer.

```sh
pip install -r requirements.txt
python3 -m unittest discover -s tests
```

- Keep one change to one pull request.
- Add a test for new behaviour.
- Write error messages in plain English that say what to do next.
- If you add to the language, update `docs/REFERENCE.md` and `docs/AI.md`.

## Write a guide in your language

Guides that teach High Native in other languages are welcome, written by people who speak them well. The keywords stay in English; explain them in your own language. Start from [docs/LEARN.md](docs/LEARN.md) and save yours as `docs/LEARN.<language code>.md`, for example `docs/LEARN.fr.md`. Run every example before sending it.
