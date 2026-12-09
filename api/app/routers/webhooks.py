import secrets

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import require_member
from app.models import Group, Membership
from app.schemas import SignatureCheckIn, SignatureCheckOut, WebhookIn, WebhookOut, WebhookTestOut
from app.services.webhooks import deliver, verify_signature

router = APIRouter(prefix="/groups/{group_id}/webhook", tags=["webhooks"])


def _group_with_webhook(db: Session, group_id: int) -> Group:
    group = db.get(Group, group_id)
    if group is None or group.webhook_url is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No webhook configured")
    return group


@router.put("", response_model=WebhookOut)
def set_webhook(
    group_id: int,
    body: WebhookIn,
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> WebhookOut:
    group = db.get(Group, group_id)
    group.webhook_url = str(body.url)
    group.webhook_secret = secrets.token_hex(32)
    db.commit()
    return WebhookOut(url=group.webhook_url, secret=group.webhook_secret)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def delete_webhook(
    group_id: int,
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> Response:
    group = db.get(Group, group_id)
    group.webhook_url = None
    group.webhook_secret = None
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/test", response_model=WebhookTestOut)
async def send_test_event(
    group_id: int,
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> WebhookTestOut:
    group = _group_with_webhook(db, group_id)
    delivered = deliver(group.webhook_url, group.webhook_secret, "ping", {"group_id": group.id})
    return WebhookTestOut(delivered=delivered)


@router.post("/verify", response_model=SignatureCheckOut)
def check_signature(
    group_id: int,
    body: SignatureCheckIn,
    membership: Membership = Depends(require_member),
    db: Session = Depends(get_db),
) -> SignatureCheckOut:
    group = _group_with_webhook(db, group_id)
    return SignatureCheckOut(valid=verify_signature(group.webhook_secret, body.body.encode(), body.signature))
