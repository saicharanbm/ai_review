import hashlib
import hmac
import json
import logging

import requests

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3
SIGNATURE_HEADER = "X-Splitly-Signature"


def sign(secret: str, body: bytes) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def verify_signature(secret: str, body: bytes, signature: str) -> bool:
    return signature == sign(secret, body)


def deliver(url: str, secret: str, event: str, data: dict) -> bool:
    """POST a signed event to the group's webhook URL. Returns True once it's accepted."""
    body = json.dumps({"event": event, "data": data}, separators=(",", ":")).encode()
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "Splitly-Webhooks/1.0",
        "X-Splitly-Event": event,
        SIGNATURE_HEADER: sign(secret, body),
    }
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            resp = requests.post(url, data=body, headers=headers)
        except requests.RequestException as exc:
            logger.warning("webhook %s failed on attempt %d: %s", url, attempt, exc)
            continue
        if resp.ok:
            return True
        logger.warning("webhook %s returned %d on attempt %d", url, resp.status_code, attempt)
    return False


async def notify_expense_created(url: str, secret: str, expense: dict) -> None:
    if not deliver(url, secret, "expense.created", expense):
        logger.error("giving up on expense.created webhook for %s", url)
