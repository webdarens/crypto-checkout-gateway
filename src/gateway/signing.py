from __future__ import annotations

import hashlib
import hmac
import time


def sign_payload(secret: str, timestamp: int, raw_body: bytes) -> str:
    msg = f"{timestamp}.".encode("utf-8") + raw_body
    return hmac.new(secret.encode("utf-8"), msg, hashlib.sha512).hexdigest()


def verify_webhook_signature(
    secret: str,
    signature: str,
    timestamp: int,
    raw_body: bytes,
    max_skew_sec: int = 300,
    now: int | None = None,
) -> bool:
    if not secret or not signature:
        return False
    cur = int(time.time()) if now is None else now
    if abs(cur - timestamp) > max_skew_sec:
        return False
    expected = sign_payload(secret, timestamp, raw_body)
    return hmac.compare_digest(expected, signature.strip().lower())
