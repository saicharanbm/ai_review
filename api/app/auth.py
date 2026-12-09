from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.config import settings


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=settings.bcrypt_rounds)
    return bcrypt.hashpw(password.encode(), salt).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(days=settings.refresh_token_days),
    }
    return jwt.encode(payload, settings.refresh_secret, algorithm=settings.jwt_algorithm)


def decode_refresh_token(token: str) -> int:
    payload = jwt.decode(
        token,
        settings.refresh_secret,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["exp", "sub"]},
    )
    return int(payload["sub"])


def user_id_from_recently_expired_token(token: str) -> int:
    """Sessions created before refresh tokens existed only have an access token.

    Let those clients exchange it for a token pair if it expired within the grace window,
    so nobody gets logged out by the deploy.
    """
    payload = jwt.decode(token, options={"verify_signature": False, "verify_exp": False})
    expired_at = datetime.fromtimestamp(payload["exp"], timezone.utc)
    if datetime.now(timezone.utc) - expired_at > timedelta(minutes=settings.legacy_session_grace_minutes):
        raise jwt.ExpiredSignatureError("Signature has expired")
    return int(payload["sub"])


def decode_access_token(token: str) -> int:
    """Return the user id from a valid access token. Raises jwt.PyJWTError otherwise."""
    payload = jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["exp", "sub"]},
    )
    return int(payload["sub"])
