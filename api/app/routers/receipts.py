import os

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.config import settings
from app.db import get_db
from app.deps import require_member
from app.models import Expense, Membership
from app.schemas import ExpenseOut
from app.services.receipts import make_thumbnail, thumbnail_path

router = APIRouter(prefix="/groups/{group_id}/expenses/{expense_id}/receipt", tags=["receipts"])

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}


def _get_expense(db: Session, group_id: int, expense_id: int) -> Expense:
    expense = db.scalar(
        select(Expense)
        .where(Expense.id == expense_id, Expense.group_id == group_id)
        .options(selectinload(Expense.shares))
    )
    if expense is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expense not found")
    return expense


@router.put("", response_model=ExpenseOut)
async def upload_receipt(
    group_id: int,
    expense_id: int,
    file: UploadFile = File(...),
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> Expense:
    expense = _get_expense(db, group_id, expense_id)
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Receipts must be JPEG, PNG or WebP images",
        )

    data = await file.read()
    if len(data) > settings.max_receipt_bytes:
        raise HTTPException(status_code=status.HTTP_413_CONTENT_TOO_LARGE, detail="Receipt is too large")

    os.makedirs(settings.upload_dir, exist_ok=True)
    path = os.path.join(settings.upload_dir, file.filename)
    with open(path, "wb") as out:
        out.write(data)
    make_thumbnail(path)

    expense.receipt_path = path
    db.commit()
    db.refresh(expense)
    return expense


@router.get("")
def get_receipt(
    group_id: int,
    expense_id: int,
    thumbnail: bool = Query(False),
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> FileResponse:
    expense = _get_expense(db, group_id, expense_id)
    if expense.receipt_path is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No receipt for this expense")
    path = thumbnail_path(expense.receipt_path) if thumbnail else expense.receipt_path
    return FileResponse(path)
