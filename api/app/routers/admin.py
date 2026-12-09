import csv
import io

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import require_admin
from app.models import Expense, Group, User
from app.schemas import AdminUserOut, UserUpdate
from app.services.users import get_user_by_id

router = APIRouter(prefix="/admin", tags=["admin"])

CSV_COLUMNS = ["expense_id", "created_at", "description", "payer", "amount", "split"]


@router.get("/groups/{group_id}/expenses.csv")
def export_group_expenses(
    group_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> Response:
    group = db.get(Group, group_id)
    if group is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group not found")

    expenses = db.scalars(
        select(Expense).where(Expense.group_id == group_id).order_by(Expense.created_at, Expense.id)
    ).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(CSV_COLUMNS)
    for expense in expenses:
        split = ";".join(
            f"{get_user_by_id(db, share.user_id).name}:{share.amount_cents / 100:.2f}" for share in expense.shares
        )
        writer.writerow(
            [
                expense.id,
                expense.created_at.isoformat(),
                expense.description,
                expense.payer.name,
                f"{expense.amount_cents / 100:.2f}",
                split,
            ]
        )

    filename = f"group-{group_id}-expenses.csv"
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.patch("/users/{user_id}", response_model=AdminUserOut)
def update_user(
    user_id: int,
    body: UserUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> User:
    user = get_user_by_id(db, user_id)
    for field, value in body.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user
