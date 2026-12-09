import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import DateTime, bindparam, text
from sqlalchemy.orm import Session

from app.models import GroupInvite

INVITE_TTL = timedelta(days=7)
MAX_PENDING_INVITES = 20


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def new_invite(group_id: int, created_by_id: int, now: datetime) -> tuple[GroupInvite, str]:
    """Build an invite and return it with its plaintext token (never stored)."""
    token = secrets.token_urlsafe(32)
    invite = GroupInvite(
        group_id=group_id,
        created_by_id=created_by_id,
        token_hash=hash_token(token),
        expires_at=now + INVITE_TTL,
    )
    return invite, token


def token_matches(invite: GroupInvite, token: str) -> bool:
    return hmac.compare_digest(invite.token_hash, hash_token(token))


def as_utc(value: datetime) -> datetime:
    # SQLite hands back naive datetimes; everything is stored in UTC.
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


def is_expired(invite: GroupInvite, now: datetime) -> bool:
    return as_utc(invite.expires_at) <= now


_PENDING_COUNT = text(
    """
    SELECT COUNT(*)
    FROM group_invites
    WHERE group_id = :group_id
      AND used_at IS NULL
      AND expires_at > :now
    """
).bindparams(bindparam("now", type_=DateTime(timezone=True)))


def pending_invite_count(db: Session, group_id: int, now: datetime) -> int:
    return db.execute(_PENDING_COUNT, {"group_id": group_id, "now": now}).scalar_one()
