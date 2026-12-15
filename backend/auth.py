"""
Authentication dependencies for FastAPI routes.

Identity comes ONLY from the signed session token in the
`Authorization: Bearer <token>` header (issued by /auth/login, /auth/register
and /auth/google — see session.py). Emails sent by the client in URLs, bodies
or the old X-User-Email header are no longer trusted for anything.

Admin rights still come from the `is_admin` flag on the user's MongoDB
document — never from .env and never from the client.
"""
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import Depends, Header, HTTPException

from .database import users_collection
from .session import read_token

_UNAUTHORIZED = HTTPException(
    status_code=401,
    detail="Please log in again.",
    headers={"WWW-Authenticate": "Bearer"},
)


def _user_from_header(authorization: str | None) -> dict | None:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    user_id = read_token(authorization[7:].strip())
    if not user_id:
        return None
    try:
        # Re-read the user every time: a deleted account's token stops working at once.
        return users_collection.find_one({"_id": ObjectId(user_id)})
    except InvalidId:
        return None


def optional_user(authorization: str | None = Header(default=None)) -> dict | None:
    """The logged-in user, or None for anonymous visitors (never raises)."""
    return _user_from_header(authorization)


def current_user(authorization: str | None = Header(default=None)) -> dict:
    """FastAPI dependency: the logged-in user's MongoDB document, or 401."""
    user = _user_from_header(authorization)
    if user is None:
        raise _UNAUTHORIZED
    return user


def is_admin_user(user: dict | None) -> bool:
    return bool(user and user.get("is_admin"))


def require_admin(user: dict = Depends(current_user)) -> str:
    """FastAPI dependency that guards admin-only routes. Returns the admin's email."""
    if not is_admin_user(user):
        raise HTTPException(status_code=403, detail="Admin access required")
    return user["email"]
