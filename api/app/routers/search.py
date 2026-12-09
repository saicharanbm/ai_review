from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import require_member
from app.models import Membership
from app.schemas import ExpenseOut, ExpenseSearchPage
from app.services.search import MAX_PAGE_SIZE, search_expenses

router = APIRouter(prefix="/groups/{group_id}/expenses", tags=["expenses"])


@router.get("/search", response_model=ExpenseSearchPage)
def search(
    group_id: int,
    q: str | None = Query(None, max_length=100),
    payer_id: int | None = None,
    min_cents: int | None = Query(None, ge=0),
    max_cents: int | None = Query(None, ge=0),
    page: int = Query(1, ge=1, description="Page number, starting at 1"),
    size: int = Query(20, ge=1),
    sort: str = Query("newest", description="newest, oldest or amount"),
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> ExpenseSearchPage:
    items, total = search_expenses(
        db,
        group_id,
        q=q,
        payer_id=payer_id,
        min_cents=min_cents,
        max_cents=max_cents,
        page=page,
        size=size,
        sort=sort,
    )
    return ExpenseSearchPage(
        items=[ExpenseOut.model_validate(e) for e in items],
        total=total,
        page=page,
        size=min(size, MAX_PAGE_SIZE),
    )
