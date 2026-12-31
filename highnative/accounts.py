"""Accounts and signing in for websites, saved next to the program.

Passwords are never kept, only a slow scrambled form of each one. Who is signed in is
tied to the visitor's cookie, which is changed whenever they sign in or out.
"""

import hashlib
import hmac
import json
import os
import secrets
import time

from . import mail, web
from . import runtime as rt

ROUNDS = 600_000
STAY = 30 * 24 * 3600          # seconds a sign-in lasts
TRIES, PAUSE = 5, 300          # wrong passwords allowed for a name, and the seconds they are counted over
_wrong = {}
CODE_LASTS, CODE_TRIES, CODE_GAP = 30 * 60, 5, 60      # reset codes: seconds, wrong guesses, seconds between emails
BUSY = 60                   # password checks a minute for the whole website; each one takes real work
_checks = []


def read(path):
    if not path.exists():
        return {"people": {}, "sessions": {}}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        raise rt.Failure(f"I couldn't read the accounts in {path.name}.") from None


def _write(path, data):
    now = time.time()
    data["sessions"] = {k: v for k, v in data["sessions"].items() if v[1] > now}
    temporary = path.with_name(path.name + ".new")
    try:
        temporary.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        os.replace(temporary, path)
    except OSError:
        raise rt.Failure("I couldn't save. Is the disk full, or the folder read-only?") from None


def session(path, key):
    """The account key signed in on this browser, or None."""
    found = read(path)["sessions"].get(key)
    return found[0] if found and found[1] > time.time() else None


def _scramble(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8", "replace"), bytes.fromhex(salt), ROUNDS).hex()


def _visit(what, button=True):
    current = web._visit(what)
    if button and not current.in_button:
        raise rt.Failure(f'"{what}" only works inside a button.')
    return current


def _refuse(current, message):
    current.messages.append(message)
    raise web.Redirect()


def _not_too_busy(current):
    now = time.monotonic()
    _checks[:] = [when for when in _checks if now - when < 60]
    if len(_checks) >= BUSY:
        _refuse(current, "The website is busy. Please try again in a minute.")
    _checks.append(now)


def _good(current, password):
    if not 8 <= len(password) <= 200:
        _refuse(current, "Please use a password of 8 to 200 characters.")


def _set_password(data, key, password):
    """Gives an account a new password, and ends every sign-in and reset code it had."""
    salt = secrets.token_hex(16)
    data["people"][key].update(salt=salt, password=_scramble(password, salt))
    data["people"][key].pop("code", None)
    data["sessions"] = {k: v for k, v in data["sessions"].items() if v[0] != key}


def _delete(data, key):
    del data["people"][key]
    data["sessions"] = {k: v for k, v in data["sessions"].items() if v[0] != key}


def _matches(person, password):
    tried = _scramble(password[:200], person["salt"] if person else "00" * 16)
    return bool(person) and hmac.compare_digest(tried, person["password"])


def _remember(current, account):
    """Signs this browser in to an account, or out when account is None."""
    visitors, visitor, namespace = current.site.visitors, current.visitor, current.site.namespace
    before = session(visitors.accounts, visitor.key)
    visitors.save(visitor, namespace)       # what changed so far in this click stays with its owner
    old = visitor.key
    visitors.renew(visitor)
    data = read(visitors.accounts)
    data["sessions"].pop(old, None)
    if account is not None:
        data["sessions"][visitor.key] = [account, time.time() + STAY]
    _write(visitors.accounts, data)
    if account is not None and before is None:
        visitors.hand_over(old, account)
    else:
        visitors.forget(old)                # nothing is left for the next person at this browser
    visitors.load(visitor, namespace)       # the rest of the click sees the new owner's values


def sign_up(name, password):
    """Makes an account and signs in. Says no if the name is taken."""
    current = _visit("sign_up")
    name, password = rt.words(name).strip(), rt.words(password)
    if not name or len(name) > 100:
        _refuse(current, "Please type a name of up to 100 characters.")
    _good(current, password)
    _not_too_busy(current)
    data = read(current.site.visitors.accounts)
    key = name.casefold()
    if key in data["people"]:
        return False
    salt = secrets.token_hex(16)
    data["people"][key] = {"name": name, "salt": salt, "password": _scramble(password, salt)}
    _write(current.site.visitors.accounts, data)
    current.site.visitors.forget(f"account:{key}")      # left by an earlier account of this name
    _remember(current, key)
    return True


def sign_in(name, password):
    current = _visit("sign_in")
    key, password = rt.words(name).strip().casefold(), rt.words(password)
    now = time.monotonic()
    recent = [when for when in _wrong.get(key, []) if now - when < PAUSE]
    if len(recent) >= TRIES:
        _refuse(current, "Too many wrong passwords. Please wait a few minutes.")
    _not_too_busy(current)
    person = read(current.site.visitors.accounts)["people"].get(key)
    # An unknown name takes as long as a wrong password.
    if not _matches(person, password):
        while len(_wrong) >= 10_000:
            del _wrong[next(iter(_wrong))]
        _wrong[key] = recent + [now]
        return False
    _wrong.pop(key, None)
    _remember(current, key)
    return True


def sign_out():
    _remember(_visit("sign_out"), None)


def signed_in_name():
    current = _visit("signed_in_name", button=False)
    path = current.site.visitors.accounts
    key = session(path, current.visitor.key)
    person = read(path)["people"].get(key) if key else None
    return person["name"] if person else None


def _mine(current, password):
    """The accounts and the signed-in account's key, when its password is right."""
    path = current.site.visitors.accounts
    key = session(path, current.visitor.key)
    data = read(path)
    if key not in data["people"]:
        _refuse(current, "Please sign in first.")
    now = time.monotonic()
    recent = [when for when in _wrong.get(key, []) if now - when < PAUSE]
    if len(recent) >= TRIES:
        _refuse(current, "Too many wrong passwords. Please wait a few minutes.")
    _not_too_busy(current)
    if not _matches(data["people"][key], rt.words(password)):
        _wrong[key] = recent + [now]
        return data, None
    return data, key


def change_password(old, new_password):
    current = _visit("change_password")
    new_password = rt.words(new_password)
    _good(current, new_password)
    data, key = _mine(current, old)
    if key is None:
        return False
    current.site.visitors.save(current.visitor, current.site.namespace)
    _set_password(data, key, new_password)
    _write(current.site.visitors.accounts, data)
    _remember(current, key)
    return True


def delete_account(password):
    current = _visit("delete_account")
    data, key = _mine(current, password)
    if key is None:
        return False
    _delete(data, key)
    _write(current.site.visitors.accounts, data)
    _remember(current, None)
    current.site.visitors.forget(f"account:{key}")
    return True


def _hidden(code):
    return hashlib.sha256(code.encode("utf-8", "replace")).hexdigest()


def send_reset_code(name):
    """Emails a code to an account whose name is an email address. It never says whether there is one."""
    current = _visit("send_reset_code")
    mail.check_settings()
    key = rt.words(name).strip().casefold()
    path = current.site.visitors.accounts
    data = read(path)
    person = data["people"].get(key)
    now = time.time()
    if not person or "@" not in key or now - person.get("code", {}).get("sent", 0) < CODE_GAP:
        return
    code = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(8))
    person["code"] = {"hidden": _hidden(code), "sent": now, "wrong": 0}
    _write(path, data)
    text = (f"Your code is {code}. It works for 30 minutes. "
            "If you didn't ask for it, you can ignore this email.")
    try:
        mail.send_email(person["name"], "Your password reset code", text)
    except rt.Failure as failure:       # showing it would tell a stranger the account exists
        print(failure, flush=True)


def reset_password(name, code, new_password):
    current = _visit("reset_password")
    new_password = rt.words(new_password)
    _good(current, new_password)
    _not_too_busy(current)
    key = rt.words(name).strip().casefold()
    path = current.site.visitors.accounts
    data = read(path)
    person = data["people"].get(key)
    kept = person.get("code") if person else None
    if not kept or time.time() - kept["sent"] > CODE_LASTS or kept["wrong"] >= CODE_TRIES:
        return False
    if not hmac.compare_digest(_hidden(rt.words(code).strip().upper()), kept["hidden"]):
        kept["wrong"] += 1
        _write(path, data)
        return False
    _set_password(data, key, new_password)
    _write(path, data)
    _wrong.pop(key, None)
    _remember(current, key)
    return True


def manage(path, action, name=""):
    """For the website's owner, from the command line."""
    data = read(path)
    if action == "list":
        return True, "\n".join(person["name"] for person in data["people"].values()) or "There are no accounts yet."
    key = name.strip().casefold()
    if key not in data["people"]:
        return False, f'There is no account called "{name}".'
    if action == "delete":
        _delete(data, key)
        values = path.with_name(path.name.removesuffix(".accounts.json") + ".visitors.json")
        if values.exists():
            try:
                saved = json.loads(values.read_text(encoding="utf-8"))
            except (ValueError, OSError):
                raise rt.Failure(f"I couldn't read the saved values in {values.name}.") from None
            if saved.pop(f"account:{key}", None) is not None:
                values.write_text(json.dumps(saved, ensure_ascii=False), encoding="utf-8")
        said = f"Deleted {name}."
    else:
        password = secrets.token_urlsafe(9)
        _set_password(data, key, password)
        said = f"New password for {name}: {password}\nAsk them to change it after signing in."
    _write(path, data)
    return True, said
