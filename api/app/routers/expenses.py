from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db import get_db
from app.deps import require_member
from app.models import Expense, ExpenseShare, Membership
from app.schemas import ExpenseCreate, ExpenseOut, ExpensePage, ExpenseUpdate
from app.services.balances import apply_balance_deltas
from app.services.money import split_cents
from app.services.users import get_user_by_id

router = APIRouter(prefix="/groups/{group_id}/expenses", tags=["expenses"])


@router.get("", response_model=ExpensePage)
def list_expenses(
    group_id: int,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> ExpensePage:
    total = db.scalar(select(func.count()).select_from(Expense).where(Expense.group_id == group_id))
    items = db.scalars(
        select(Expense)
        .where(Expense.group_id == group_id)
        .options(selectinload(Expense.shares))
        .order_by(Expense.created_at.desc(), Expense.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return ExpensePage(items=[ExpenseOut.model_validate(e) for e in items], total=total or 0)


@router.post("", response_model=ExpenseOut, status_code=status.HTTP_201_CREATED)
def create_expense(
    group_id: int,
    body: ExpenseCreate,
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> Expense:
    payer_id = body.payer_id if body.payer_id is not None else membership.user_id
    participant_ids = list(dict.fromkeys(body.participant_ids))  # de-dupe, keep order

    member_ids = set(db.scalars(select(Membership.user_id).where(Membership.group_id == group_id)))
    not_members = ({payer_id} | set(participant_ids)) - member_ids
    if not_members:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Not members of this group: {sorted(not_members)}",
        )

    participants = [get_user_by_id(db, user_id) for user_id in participant_ids]
    amounts = split_cents(body.amount_cents, len(participants))
    expense = Expense(
        group_id=group_id,
        payer_id=payer_id,
        description=body.description,
        amount_cents=body.amount_cents,
        notes=body.notes,
        shares=[ExpenseShare(user_id=user.id, amount_cents=amount) for user, amount in zip(participants, amounts)],
    )
    db.add(expense)

    deltas = {payer_id: body.amount_cents}
    for share in expense.shares:
        deltas[share.user_id] = deltas.get(share.user_id, 0) - share.amount_cents
    apply_balance_deltas(db, group_id, deltas)

    db.commit()
    db.refresh(expense)
    return expense


def _get_own_expense(db: Session, group_id: int, expense_id: int, user_id: int) -> Expense:
    expense = db.scalar(
        select(Expense)
        .where(Expense.id == expense_id, Expense.group_id == group_id)
        .options(selectinload(Expense.shares))
    )
    if expense is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expense not found")
    if expense.payer_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the payer can change this expense")
    return expense


@router.patch("/{expense_id}", response_model=ExpenseOut)
def update_expense(
    group_id: int,
    expense_id: int,
    body: ExpenseUpdate,
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> Expense:
    expense = _get_own_expense(db, group_id, expense_id, membership.user_id)
    changes = body.model_dump(exclude_unset=True)

    if "description" in changes and changes["description"] is not None:
        expense.description = changes["description"]
    if "notes" in changes:
        expense.notes = changes["notes"] or None

    new_amount = changes.get("amount_cents")
    if new_amount is not None and new_amount != expense.amount_cents:
        shares = sorted(expense.shares, key=lambda s: s.id)
        new_amounts = split_cents(new_amount, len(shares))
        deltas = {expense.payer_id: new_amount - expense.amount_cents}
        for share, amount in zip(shares, new_amounts):
            deltas[share.user_id] = deltas.get(share.user_id, 0) - (amount - share.amount_cents)
            share.amount_cents = amount
        expense.amount_cents = new_amount
        apply_balance_deltas(db, group_id, deltas)

    db.commit()
    db.refresh(expense)
    return expense


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(
    group_id: int,
    expense_id: int,
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> Response:
    expense = _get_own_expense(db, group_id, expense_id, membership.user_id)

    deltas = {expense.payer_id: -expense.amount_cents}
    for share in expense.shares:
        deltas[share.user_id] = deltas.get(share.user_id, 0) + share.amount_cents
    apply_balance_deltas(db, group_id, deltas)

    db.delete(expense)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
