from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class SignupIn(BaseModel):
    email: str = Field(max_length=255, pattern=EMAIL_PATTERN)
    name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    name: str


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    email: str | None = Field(default=None, max_length=255, pattern=EMAIL_PATTERN)


class GroupCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class GroupOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime


class GroupListItem(GroupOut):
    my_balance_cents: int


class MemberOut(BaseModel):
    user_id: int
    name: str
    balance_cents: int


class TransferOut(BaseModel):
    from_user_id: int
    to_user_id: int
    amount_cents: int


class GroupDetailOut(GroupOut):
    members: list[MemberOut]
    suggested_transfers: list[TransferOut]


class AddMemberIn(BaseModel):
    user_id: int


class ExpenseCreate(BaseModel):
    description: str = Field(min_length=1, max_length=200)
    amount_cents: int = Field(gt=0, le=100_000_000)
    payer_id: int | None = None
    participant_ids: list[int] = Field(min_length=1, max_length=50)


class ShareOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    amount_cents: int


class ExpenseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    group_id: int
    payer_id: int
    description: str
    amount_cents: int
    created_at: datetime
    shares: list[ShareOut]


class ExpensePage(BaseModel):
    items: list[ExpenseOut]
    total: int


class PayerTotalOut(BaseModel):
    user_id: int
    name: str
    total_cents: int


class SpendSummaryOut(BaseModel):
    total_cents: int
    expense_count: int
    by_payer: list[PayerTotalOut]


Frequency = Literal["weekly", "monthly"]


class RecurringCreate(BaseModel):
    description: str = Field(min_length=1, max_length=200)
    amount_cents: int = Field(gt=0, le=100_000_000)
    payer_id: int | None = None
    participant_ids: list[int] = Field(min_length=1, max_length=50)
    frequency: Frequency
    start_date: date


class RecurringUpdate(BaseModel):
    description: str | None = Field(default=None, min_length=1, max_length=200)
    amount_cents: int | None = Field(default=None, gt=0, le=100_000_000)
    active: bool | None = None


class RecurringOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    group_id: int
    payer_id: int
    description: str
    amount_cents: int
    participant_ids: list[int]
    frequency: Frequency
    next_run_at: datetime
    last_run_at: datetime | None
    active: bool
    created_at: datetime
