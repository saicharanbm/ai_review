from sqlalchemy import select, text
from sqlalchemy.orm import Session, selectinload

from app.models import Expense

MAX_PAGE_SIZE = 100

SORTS = {
    "newest": "e.created_at DESC, e.id DESC",
    "oldest": "e.created_at ASC, e.id ASC",
    "amount": "e.amount_cents DESC, e.id DESC",
}


def search_expenses(
    db: Session,
    group_id: int,
    q: str | None = None,
    payer_id: int | None = None,
    min_cents: int | None = None,
    max_cents: int | None = None,
    page: int = 1,
    size: int = 20,
    sort: str = "newest",
) -> tuple[list[Expense], int]:
    clauses = ["e.group_id = :group_id"]
    params: dict[str, object] = {"group_id": group_id}

    if q:
        clauses.append("LOWER(e.description) LIKE :q")
        params["q"] = f"%{q.strip().lower()}%"
    if payer_id is not None:
        clauses.append("e.payer_id = :payer_id")
        params["payer_id"] = payer_id
    if min_cents is not None:
        clauses.append("e.amount_cents >= :min_cents")
        params["min_cents"] = min_cents
    if max_cents is not None:
        clauses.append("e.amount_cents <= :max_cents")
        params["max_cents"] = max_cents

    where = " AND ".join(clauses)
    total = db.execute(text(f"SELECT COUNT(*) FROM expenses e WHERE {where}"), params).scalar_one()

    size = min(size, MAX_PAGE_SIZE)
    offset = (page - 1) * size
    order_by = SORTS.get(sort, sort)
    ids = (
        db.execute(
            text(
                f"SELECT e.id FROM expenses e WHERE {where} "
                f"ORDER BY {order_by} LIMIT :limit OFFSET :offset"
            ),
            {**params, "limit": size, "offset": offset},
        )
        .scalars()
        .all()
    )
    if not ids:
        return [], total

    expenses = db.scalars(select(Expense).where(Expense.id.in_(ids)).options(selectinload(Expense.shares))).all()
    by_id = {e.id: e for e in expenses}
    return [by_id[i] for i in ids], total
