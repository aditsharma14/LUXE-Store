"""
Shared shaping of MongoDB user documents for API responses.
"""
from .images import to_data_url
from ..session import create_token


def public_user(user: dict) -> dict:
    """Shape a MongoDB user document for API responses (never leak password_hash)."""
    avatar = None
    if user.get("avatar_data") and user.get("avatar_content_type"):
        avatar = to_data_url(user["avatar_data"], user["avatar_content_type"])
    return {"username": user["username"], "email": user["email"], "avatar": avatar}


def login_response(user: dict, message: str) -> dict:
    """Public profile + a fresh signed session token (sent back on login/register)."""
    return {"message": message, **public_user(user), "token": create_token(user["_id"]),
            "is_admin": bool(user.get("is_admin"))}
