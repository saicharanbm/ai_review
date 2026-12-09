from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user, require_member
from app.models import Group, GroupInvite, Membership, User
from app.schemas import AcceptInviteIn, GroupOut, InviteCreatedOut, InviteOut
from app.services.invites import (
    MAX_PENDING_INVITES,
    as_utc,
    is_expired,
    new_invite,
    pending_invite_count,
    token_matches,
)

router = APIRouter(tags=["invites"])


@router.post("/groups/{group_id}/invites", response_model=InviteCreatedOut, status_code=status.HTTP_201_CREATED)
def create_invite(
    group_id: int,
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> InviteCreatedOut:
    now = datetime.now(timezone.utc)
    if pending_invite_count(db, group_id, now) >= MAX_PENDING_INVITES:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many pending invites")
    invite, token = new_invite(group_id, membership.user_id, now)
    db.add(invite)
    db.commit()
    return InviteCreatedOut(
        id=invite.id,
        group_id=invite.group_id,
        created_by_id=invite.created_by_id,
        expires_at=as_utc(invite.expires_at),
        token=token,
    )


@router.get("/groups/{group_id}/invites", response_model=list[InviteOut])
def list_pending_invites(
    group_id: int,
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> list[GroupInvite]:
    now = datetime.now(timezone.utc)
    invites = db.scalars(
        select(GroupInvite)
        .where(GroupInvite.group_id == group_id, GroupInvite.used_at.is_(None))
        .order_by(GroupInvite.created_at.desc(), GroupInvite.id.desc())
    ).all()
    return [invite for invite in invites if not is_expired(invite, now)]


@router.delete("/groups/{group_id}/invites/{invite_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_invite(
    group_id: int,
    invite_id: int,
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> Response:
    invite = db.scalar(
        select(GroupInvite).where(
            GroupInvite.id == invite_id, GroupInvite.group_id == group_id, GroupInvite.used_at.is_(None)
        )
    )
    if invite is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invite not found")
    if invite.created_by_id != membership.user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the person who sent it can revoke it")
    db.delete(invite)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/invites/{invite_id}/accept", response_model=GroupOut)
def accept_invite(
    invite_id: int,
    body: AcceptInviteIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Group:
    not_found = HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invite not found")
    # Lock the row so two people can't redeem the same invite concurrently.
    invite = db.scalar(select(GroupInvite).where(GroupInvite.id == invite_id).with_for_update())
    if invite is None or not token_matches(invite, body.token):
        raise not_found

    now = datetime.now(timezone.utc)
    if invite.used_at is not None or is_expired(invite, now):
        raise HTTPException(status_code=status.HTTP_410_GONE, detail="This invite has expired or was already used")

    already_member = db.scalar(
        select(Membership.id).where(Membership.group_id == invite.group_id, Membership.user_id == user.id)
    )
    if already_member is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="You're already in this group")

    try:
        db.add(Membership(group_id=invite.group_id, user_id=user.id))
        invite.used_at = now
        invite.used_by_id = user.id
        db.commit()
    except Exception:
        db.rollback()
        raise

    return db.get(Group, invite.group_id)
