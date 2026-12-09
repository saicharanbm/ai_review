from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import require_member
from app.models import Membership, Settlement
from app.schemas import SettlementCreate, SettlementOut

router = APIRouter(prefix="/groups/{group_id}/settlements", tags=["settlements"])


@router.get("", response_model=list[SettlementOut])
def list_settlements(
    group_id: int,
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> list[Settlement]:
    return list(
        db.scalars(
            select(Settlement)
            .where(Settlement.group_id == group_id)
            .order_by(Settlement.created_at.desc(), Settlement.id.desc())
        )
    )


@router.post("", response_model=SettlementOut, status_code=status.HTTP_201_CREATED)
def record_settlement(
    group_id: int,
    body: SettlementCreate,
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> Settlement:
    from_user_id = body.from_user_id if body.from_user_id is not None else membership.user_id

    payer = db.scalar(
        select(Membership).where(Membership.group_id == group_id, Membership.user_id == from_user_id)
    )
    payee = db.scalar(
        select(Membership).where(Membership.group_id == group_id, Membership.user_id == body.to_user_id)
    )
    if payer is None or payee is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Both people must be members of this group",
        )

    payer.balance_cents = payer.balance_cents + body.amount_cents
    payee.balance_cents = payee.balance_cents - body.amount_cents
    db.commit()

    settlement = Settlement(
        group_id=group_id,
        from_user_id=from_user_id,
        to_user_id=body.to_user_id,
        amount_cents=body.amount_cents,
    )
    db.add(settlement)
    db.commit()
    db.refresh(settlement)
    return settlement
