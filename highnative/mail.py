"""Sending email through your own email provider's server (SMTP).

The settings come from the computer, never from the program, so a password is not shared with the code.
"""

import os
import smtplib
import ssl
import time
from concurrent.futures import ThreadPoolExecutor
from email.message import EmailMessage

from . import runtime as rt

MOST, HOUR = 100, 3600      # most emails one running program sends in an hour, so a website can't be used to flood
_sent = []
_post = ThreadPoolExecutor(max_workers=4)      # finishes what is waiting before the program ends


def _address(value, what):
    address = rt.words(value).strip()
    if address.count("@") != 1 or any(c in address for c in ' ,;<>\r\n') or not all(address.split("@")):
        raise rt.Failure(f'{what} needs one email address, not "{address}".')
    return address


def check_settings():
    if not os.environ.get("HN_EMAIL_SERVER") or not (os.environ.get("HN_EMAIL_FROM") or os.environ.get("HN_EMAIL_USER")):
        raise rt.Failure("Email isn't set up. Set HN_EMAIL_SERVER and HN_EMAIL_FROM, and if your provider asks "
                         "for them, HN_EMAIL_USER and HN_EMAIL_PASSWORD.")


def send_email(to, subject, text):
    """On a website the email is sent on the side, so a slow server holds nobody up."""
    from . import web

    check_settings()
    server = os.environ.get("HN_EMAIL_SERVER", "")
    user, password = os.environ.get("HN_EMAIL_USER"), os.environ.get("HN_EMAIL_PASSWORD")
    sender = os.environ.get("HN_EMAIL_FROM") or user
    message = EmailMessage()
    message["To"] = _address(to, "send_email")
    message["From"] = sender
    message["Subject"] = " ".join(rt.words(subject).split())
    message.set_content(rt.words(text))
    now = time.monotonic()
    _sent[:] = [when for when in _sent if now - when < HOUR]
    if len(_sent) >= MOST:
        raise rt.Failure(f"I've sent {MOST} emails in the last hour, so I've stopped for now.")
    _sent.append(now)
    if web.visit is None:
        _deliver(server, user, password, message)
    else:
        _post.submit(_deliver, server, user, password, message).add_done_callback(_report)


def _report(job):
    if job.exception():
        print(job.exception(), flush=True)


def _deliver(server, user, password, message):
    host, _, port = server.partition(":")
    try:
        port = int(port or 587)
        context = ssl.create_default_context()
        if port == 465:
            connection = smtplib.SMTP_SSL(host, port, timeout=15, context=context)
        else:
            connection = smtplib.SMTP(host, port, timeout=15)
        with connection:
            if port != 465:
                connection.ehlo()
                if connection.has_extn("starttls"):
                    connection.starttls(context=context)
                elif host not in ("localhost", "127.0.0.1"):
                    raise rt.Failure("That email server can't keep the message private, so I didn't send it.")
            if user and password:
                connection.login(user, password)
            connection.send_message(message)
    except (OSError, ValueError, smtplib.SMTPException) as error:
        raise rt.Failure(f"I couldn't send the email: {error}") from None
