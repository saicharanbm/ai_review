from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Expense, ExpenseShare, Membership
from app.services.balances import apply_balance_deltas
from app.services.money import split_cents
from app.services.users import get_user_by_id


class NotGroupMembers(ValueError):
    def __init__(self, user_ids: list[int]):
        super().__init__(f"Not members of this group: {user_ids}")
        self.user_ids = user_ids


def ensure_members(db: Session, group_id: int, user_ids: set[int]) -> None:
    member_ids = set(db.scalars(select(Membership.user_id).where(Membership.group_id == group_id)))
    missing = user_ids - member_ids
    if missing:
        raise NotGroupMembers(sorted(missing))


def record_expense(
    db: Session,
    *,
    group_id: int,
    payer_id: int,
    description: str,
    amount_cents: int,
    participant_ids: list[int],
) -> Expense:
    """Create an expense split equally between participants and update cached balances.

    Does not commit; the caller owns the transaction.
    """
    participant_ids = list(dict.fromkeys(participant_ids))  # de-dupe, keep order
    ensure_members(db, group_id, {payer_id, *participant_ids})

    participants = [get_user_by_id(db, user_id) for user_id in participant_ids]
    amounts = split_cents(amount_cents, len(participants))
    expense = Expense(
        group_id=group_id,
        payer_id=payer_id,
        description=description,
        amount_cents=amount_cents,
        shares=[ExpenseShare(user_id=user.id, amount_cents=amount) for user, amount in zip(participants, amounts)],
    )
    db.add(expense)

    deltas = {payer_id: amount_cents}
    for share in expense.shares:
        deltas[share.user_id] = deltas.get(share.user_id, 0) - share.amount_cents
    apply_balance_deltas(db, group_id, deltas)
    return expense
