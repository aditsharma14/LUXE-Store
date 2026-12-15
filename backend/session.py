"""
Signed session tokens (stdlib only: HMAC-SHA256).

Before this, "identity" was whatever email the browser sent — in a URL, a JSON
body or an X-User-Email header — so anyone could act as anyone, including an
admin. Now the server issues a token at login, and every protected route reads
the user from that token instead of trusting the client.

Token format:  base64url(json{"sub": <user _id>, "exp": <unix ts>}) "." base64url(hmac)

`sub` is the MongoDB user id, not the email, so changing your email doesn't
invalidate your session. Tokens can't be forged without SESSION_SECRET.
"""
import base64
import hashlib
import hmac
import json
import logging
import secrets
import time

from .config import settings

logger = logging.getLogger(__name__)

SESSION_TTL_SECONDS = 7 * 24 * 3600

if settings.session_secret:
    _SECRET = settings.session_secret.encode("utf-8")
else:
    # Still secure, but every restart logs everyone out. Set SESSION_SECRET in .env.
    _SECRET = secrets.token_bytes(32)
    logger.warning("SESSION_SECRET is not set — using a random one; sessions reset on restart.")


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(payload: str) -> str:
    return _b64(hmac.new(_SECRET, payload.encode("ascii"), hashlib.sha256).digest())


def create_token(user_id: str, ttl_seconds: int = SESSION_TTL_SECONDS) -> str:
    payload = _b64(json.dumps({"sub": str(user_id), "exp": int(time.time()) + ttl_seconds}).encode("utf-8"))
    return f"{payload}.{_sign(payload)}"


def read_token(token: str) -> str | None:
    """Return the user id inside a valid, unexpired token — otherwise None."""
    try:
        payload, signature = token.split(".", 1)
        if not hmac.compare_digest(signature, _sign(payload)):  # constant-time compare
            return None
        data = json.loads(_unb64(payload))
        if int(data["exp"]) < time.time():
            return None
        return str(data["sub"])
    except (ValueError, KeyError, TypeError):
        return None
