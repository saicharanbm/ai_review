import logging

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    hash_password,
    user_id_from_recently_expired_token,
    verify_password,
)
from app.db import get_db
from app.models import User
from app.schemas import LoginIn, RefreshIn, SignupIn, TokenOut
from app.services.users import UserNotFound, get_user_by_email, get_user_by_id

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


def _issue_tokens(user_id: int) -> TokenOut:
    return TokenOut(access_token=create_access_token(user_id), refresh_token=create_refresh_token(user_id))


@router.post("/signup", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def signup(body: SignupIn, db: Session = Depends(get_db)) -> TokenOut:
    email = body.email.strip().lower()
    if get_user_by_email(db, email) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    user = User(email=email, name=body.name, password_hash=hash_password(body.password))
    db.add(user)
    db.commit()
    return _issue_tokens(user.id)


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)) -> TokenOut:
    user = get_user_by_email(db, body.email)
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    return _issue_tokens(user.id)


@router.post("/refresh", response_model=TokenOut)
def refresh(body: RefreshIn, db: Session = Depends(get_db)) -> TokenOut:
    invalid = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    try:
        user_id = decode_refresh_token(body.refresh_token)
    except jwt.InvalidTokenError:
        try:
            user_id = user_id_from_recently_expired_token(body.refresh_token)
        except (jwt.PyJWTError, KeyError, ValueError):
            raise invalid

    try:
        get_user_by_id(db, user_id)
    except UserNotFound:
        raise invalid

    logger.info("refreshed session user_id=%s refresh_token=%s", user_id, body.refresh_token)
    return _issue_tokens(user_id)
