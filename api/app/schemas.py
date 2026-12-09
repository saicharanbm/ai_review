from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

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
    percentages: list[float] | None = None

    @model_validator(mode="after")
    def check_percentages(self) -> "ExpenseCreate":
        if self.percentages is None:
            return self
        if len(self.percentages) != len(self.participant_ids):
            raise ValueError("percentages must have one entry per participant")
        if len(set(self.participant_ids)) != len(self.participant_ids):
            raise ValueError("participant_ids must be unique when using percentages")
        if any(p < 0 for p in self.percentages):
            raise ValueError("percentages can't be negative")
        if sum(self.percentages) > 100:
            raise ValueError("percentages can't add up to more than 100")
        return self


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
