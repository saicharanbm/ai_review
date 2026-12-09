from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import require_member
from app.models import Membership, RecurringExpense
from app.schemas import RecurringCreate, RecurringOut, RecurringUpdate
from app.services.expenses import NotGroupMembers, ensure_members
from app.services.recurring import first_run_at

router = APIRouter(prefix="/groups/{group_id}/recurring", tags=["recurring"])


def _get_editable(db: Session, group_id: int, recurring_id: int, user_id: int) -> RecurringExpense:
    item = db.scalar(
        select(RecurringExpense).where(RecurringExpense.id == recurring_id, RecurringExpense.group_id == group_id)
    )
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recurring expense not found")
    if user_id not in (item.created_by_id, item.payer_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the creator or payer can change this recurring expense",
        )
    return item


@router.get("", response_model=list[RecurringOut])
def list_recurring(
    group_id: int,
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> list[RecurringExpense]:
    return list(
        db.scalars(
            select(RecurringExpense)
            .where(RecurringExpense.group_id == group_id)
            .order_by(RecurringExpense.next_run_at, RecurringExpense.id)
        )
    )


@router.post("", response_model=RecurringOut, status_code=status.HTTP_201_CREATED)
def create_recurring(
    group_id: int,
    body: RecurringCreate,
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> RecurringExpense:
    payer_id = body.payer_id if body.payer_id is not None else membership.user_id
    participant_ids = list(dict.fromkeys(body.participant_ids))
    try:
        ensure_members(db, group_id, {payer_id, *participant_ids})
    except NotGroupMembers as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc))

    item = RecurringExpense(
        group_id=group_id,
        created_by_id=membership.user_id,
        payer_id=payer_id,
        description=body.description,
        amount_cents=body.amount_cents,
        participant_ids=participant_ids,
        frequency=body.frequency,
        next_run_at=first_run_at(body.start_date),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/{recurring_id}", response_model=RecurringOut)
def update_recurring(
    group_id: int,
    recurring_id: int,
    body: RecurringUpdate,
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> RecurringExpense:
    item = _get_editable(db, group_id, recurring_id, membership.user_id)
    for field, value in body.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{recurring_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_recurring(
    group_id: int,
    recurring_id: int,
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> Response:
    item = _get_editable(db, group_id, recurring_id, membership.user_id)
    db.delete(item)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
