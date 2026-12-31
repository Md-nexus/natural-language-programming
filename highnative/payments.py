"""Taking payments through any provider, by way of a small Python plug-in.

HN_PAYMENTS names the plug-in file (or "test", which takes no money). It needs two functions:

    start(amount, currency, email, reference, return_address)  -> the https address of the checkout
    check(reference)  -> {"amount": ..., "currency": ...} once that is paid, otherwise None

The provider's secret key stays in the computer's settings, read by the plug-in.
"""

import importlib.util
import json
import os
import secrets
from urllib.parse import quote

from . import accounts, web
from . import runtime as rt


def _path(current):
    return current.site.visitors.accounts.with_name(
        current.site.visitors.accounts.name.removesuffix(".accounts.json") + ".payments.json")


def _read(path):
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        raise rt.Failure(f"I couldn't read the payments in {path.name}.") from None


def _write(path, data):
    temporary = path.with_name(path.name + ".new")
    try:
        temporary.write_text(json.dumps(data), encoding="utf-8")
        os.replace(temporary, path)
    except OSError:
        raise rt.Failure("I couldn't save. Is the disk full, or the folder read-only?") from None


def _plugin():
    """The plug-in named in HN_PAYMENTS, or None for test payments."""
    name = os.environ.get("HN_PAYMENTS", "").strip()
    if not name:
        raise rt.Failure("Payments aren't set up. Set HN_PAYMENTS to your provider's Python file, or to test.")
    if name == "test":
        if os.environ.get("HN_PUBLIC_ADDRESS"):
            raise rt.Failure("Test payments take no money, so they don't work on a published website.")
        return None
    path = web.folder / name
    if not path.is_file():
        raise rt.Failure(f"I can't find the payment file {name}.")
    spec = importlib.util.spec_from_file_location("hn_payment_provider", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _visit(what):
    current = web._visit(what)
    if not current.in_button:
        raise rt.Failure(f'"{what}" only works inside a button.')
    return current


def _account(current):
    return accounts.session(current.site.visitors.accounts, current.visitor.key)


def start_payment(amount, currency, email):
    """Sends the visitor to pay. They come back to this page with ?reference=... in the address."""
    current = _visit("start_payment")
    if not isinstance(amount, (int, float)) or isinstance(amount, bool) or not 0 < amount < 10**12:
        raise rt.Failure(f"start_payment needs an amount above 0, not {rt.words(amount)}.")
    currency = rt.words(currency).strip().upper()
    if len(currency) != 3 or not currency.isalpha():
        raise rt.Failure("start_payment needs a three letter currency, such as USD, NGN or EUR.")
    plugin = _plugin()
    reference = "hn" + secrets.token_hex(16)
    page = "" if current.page == "home" else quote(current.page)
    if current.argument is not None:
        page += "/" + quote(str(current.argument), safe="")
    back = f"/{page}?reference={reference}"
    if plugin:
        address = plugin.start(amount, currency, rt.words(email).strip(), reference, web.base + back)
        if not isinstance(address, str) or not address.startswith("https://") or any(c <= " " or c > "~" for c in address):
            raise rt.Failure("The payment file didn't give an https address to pay at.")
    path = _path(current)
    data = _read(path)
    data[reference] = {"amount": amount, "currency": currency, "account": _account(current), "taken": False}
    _write(path, data)
    if plugin:
        raise web.Redirect(address, away=True)
    raise web.Redirect(back)


def take_payment(reference):
    """The amount paid, once. Nothing if it isn't paid, was already taken, or isn't this person's."""
    current = _visit("take_payment")
    reference = rt.words(reference).strip()
    path = _path(current)
    data = _read(path)
    kept = data.get(reference)
    if not kept or kept["taken"] or (kept["account"] and kept["account"] != _account(current)):
        return None
    plugin = _plugin()
    if plugin:
        paid = plugin.check(reference)
        if not paid:
            return None
        try:
            enough = (float(paid["amount"]) >= kept["amount"]
                      and str(paid["currency"]).upper() == kept["currency"])
        except (KeyError, TypeError, ValueError):
            raise rt.Failure("The payment file's answer needs an amount and a currency.") from None
        if not enough:
            return None
    kept["taken"] = True
    _write(path, data)
    return kept["amount"]
