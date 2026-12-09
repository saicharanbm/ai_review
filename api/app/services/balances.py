from dataclasses import dataclass

from sqlalchemy import select, text, update
from sqlalchemy.orm import Session

from app.models import Membership, User


@dataclass(frozen=True)
class MemberBalance:
    user_id: int
    name: str
    balance_cents: int


@dataclass(frozen=True)
class Transfer:
    from_user_id: int
    to_user_id: int
    amount_cents: int


def apply_balance_deltas(db: Session, group_id: int, deltas: dict[int, int]) -> None:
    """Adjust cached member balances in place.

    A positive delta means the group now owes that member more. The update is a single
    ``balance = balance + delta`` statement per member, so concurrent requests can't lose writes.
    """
    for user_id, delta in deltas.items():
        if delta == 0:
            continue
        db.execute(
            update(Membership)
            .where(Membership.group_id == group_id, Membership.user_id == user_id)
            .values(balance_cents=Membership.balance_cents + delta)
        )


def group_balances(db: Session, group_id: int) -> list[MemberBalance]:
    rows = db.execute(
        select(Membership.user_id, User.name, Membership.balance_cents)
        .join(User, User.id == Membership.user_id)
        .where(Membership.group_id == group_id)
        .order_by(Membership.user_id)
    ).all()
    return [MemberBalance(user_id=r.user_id, name=r.name, balance_cents=r.balance_cents) for r in rows]


def suggest_transfers(balances: list[MemberBalance]) -> list[Transfer]:
    """Greedy settle-up plan: the biggest debtor pays the biggest creditor until everyone is even.

    Balances in a group always sum to zero, so this terminates with at most n - 1 transfers.
    """
    debtors = sorted(([-b.balance_cents, b.user_id] for b in balances if b.balance_cents < 0), reverse=True)
    creditors = sorted(([b.balance_cents, b.user_id] for b in balances if b.balance_cents > 0), reverse=True)

    transfers: list[Transfer] = []
    i = j = 0
    while i < len(debtors) and j < len(creditors):
        amount = min(debtors[i][0], creditors[j][0])
        transfers.append(Transfer(from_user_id=debtors[i][1], to_user_id=creditors[j][1], amount_cents=amount))
        debtors[i][0] -= amount
        creditors[j][0] -= amount
        if debtors[i][0] == 0:
            i += 1
        if creditors[j][0] == 0:
            j += 1
    return transfers


_SPEND_BY_PAYER = text(
    """
    SELECT e.payer_id AS user_id,
           u.name AS name,
           SUM(e.amount_cents) AS total_cents,
           COUNT(*) AS expense_count
    FROM expenses e
    JOIN users u ON u.id = e.payer_id
    WHERE e.group_id = :group_id
    GROUP BY e.payer_id, u.name
    ORDER BY total_cents DESC
    """
)


def spend_summary(db: Session, group_id: int) -> dict:
    rows = db.execute(_SPEND_BY_PAYER, {"group_id": group_id}).mappings().all()
    by_payer = [
        {"user_id": r["user_id"], "name": r["name"], "total_cents": int(r["total_cents"])} for r in rows
    ]
    return {
        "total_cents": sum(p["total_cents"] for p in by_payer),
        "expense_count": sum(int(r["expense_count"]) for r in rows),
        "by_payer": by_payer,
    }
