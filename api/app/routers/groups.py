from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user, require_member
from app.models import Group, Membership, User
from app.schemas import (
    AddMemberIn,
    GroupCreate,
    GroupDetailOut,
    GroupListItem,
    GroupOut,
    MemberOut,
    SpendSummaryOut,
    TransferOut,
)
from app.services.balances import group_balances, spend_summary, suggest_transfers
from app.services.group_cache import cache_group, get_cached_group, invalidate_group
from app.services.users import get_user_by_id

router = APIRouter(prefix="/groups", tags=["groups"])


@router.post("", response_model=GroupOut, status_code=status.HTTP_201_CREATED)
def create_group(
    body: GroupCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Group:
    group = Group(name=body.name, created_by_id=user.id)
    group.memberships.append(Membership(user_id=user.id))
    db.add(group)
    db.commit()
    db.refresh(group)
    return group


@router.get("", response_model=list[GroupListItem])
def list_groups(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[GroupListItem]:
    rows = db.execute(
        select(Group, Membership.balance_cents)
        .join(Membership, Membership.group_id == Group.id)
        .where(Membership.user_id == user.id)
        .order_by(Group.created_at.desc(), Group.id.desc())
    ).all()
    return [
        GroupListItem(id=group.id, name=group.name, created_at=group.created_at, my_balance_cents=balance)
        for group, balance in rows
    ]


@router.get("/{group_id}", response_model=GroupDetailOut)
def get_group(
    group_id: int,
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> GroupDetailOut:
    cached = get_cached_group(group_id)
    if cached is not None:
        return cached

    group = db.get(Group, group_id)
    balances = group_balances(db, group_id)
    detail = GroupDetailOut(
        id=group.id,
        name=group.name,
        created_at=group.created_at,
        members=[MemberOut(user_id=b.user_id, name=b.name, balance_cents=b.balance_cents) for b in balances],
        suggested_transfers=[
            TransferOut(from_user_id=t.from_user_id, to_user_id=t.to_user_id, amount_cents=t.amount_cents)
            for t in suggest_transfers(balances)
        ],
        my_balance_cents=membership.balance_cents,
    )
    cache_group(group_id, detail)
    return detail


@router.post("/{group_id}/members", response_model=MemberOut, status_code=status.HTTP_201_CREATED)
def add_member(
    group_id: int,
    body: AddMemberIn,
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> MemberOut:
    user = get_user_by_id(db, body.user_id)
    existing = db.scalar(
        select(Membership.id).where(Membership.group_id == group_id, Membership.user_id == user.id)
    )
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Already a member")
    db.add(Membership(group_id=group_id, user_id=user.id))
    db.commit()
    invalidate_group(group_id)
    return MemberOut(user_id=user.id, name=user.name, balance_cents=0)


@router.get("/{group_id}/summary", response_model=SpendSummaryOut)
def get_summary(
    group_id: int,
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> dict:
    return spend_summary(db, group_id)
