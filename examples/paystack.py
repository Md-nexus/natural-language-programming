"""Paystack plug-in for High Native payments.

Copy this file next to your program, then set HN_PAYMENTS=paystack.py and
PAYSTACK_SECRET_KEY to your secret key (the test key while you are trying it).
Tested against a stand-in only, not against Paystack itself.
"""

import json
import os
import urllib.request

API = "https://api.paystack.co"


def _ask(path, body=None):
    key = os.environ.get("PAYSTACK_SECRET_KEY")
    if not key:
        raise RuntimeError("Set PAYSTACK_SECRET_KEY to use Paystack.")
    request = urllib.request.Request(
        API + path, data=json.dumps(body).encode() if body else None,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "HighNative"})
    with urllib.request.urlopen(request, timeout=15) as reply:
        answer = json.load(reply)
    if not answer.get("status"):
        raise RuntimeError(f"Paystack said: {answer.get('message')}")
    return answer["data"]


def start(amount, currency, email, reference, return_address):
    # Paystack counts in kobo, a hundredth of the currency.
    return _ask("/transaction/initialize", {
        "amount": round(amount * 100), "currency": currency, "email": email,
        "reference": reference, "callback_url": return_address})["authorization_url"]


def check(reference):
    found = _ask(f"/transaction/verify/{reference}")
    if found.get("status") != "success":
        return None
    return {"amount": found["amount"] / 100, "currency": found["currency"]}
