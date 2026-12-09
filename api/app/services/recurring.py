from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import RecurringExpense
from app.services.expenses import record_expense

# Recurring expenses are posted at 09:00 UTC on their due date.
RUN_AT = time(9, 0, tzinfo=timezone.utc)


def first_run_at(start_date: date) -> datetime:
    return datetime.combine(start_date, RUN_AT)


def advance(run_at: datetime, frequency: str) -> datetime:
    """Return the next run after ``run_at`` for the given frequency."""
    if frequency == "weekly":
        return run_at + timedelta(weeks=1)
    if frequency == "monthly":
        if run_at.month == 12:
            return run_at.replace(year=run_at.year + 1, month=1)
        return run_at.replace(month=run_at.month + 1)
    raise ValueError(f"Unknown frequency: {frequency}")


def run_due(db: Session, now: datetime | None = None) -> int:
    """Post every active recurring expense that is due and schedule its next run.

    Missed runs (for example while the scheduler was down) are not backfilled: each
    recurring expense posts at most once per call and then jumps to its next future date.
    Returns the number of expenses created.
    """
    now = now or datetime.now()
    due = db.scalars(
        select(RecurringExpense)
        .where(RecurringExpense.active.is_(True), RecurringExpense.next_run_at <= now)
        .order_by(RecurringExpense.next_run_at)
        .with_for_update(skip_locked=True)
    ).all()

    for item in due:
        record_expense(
            db,
            group_id=item.group_id,
            payer_id=item.payer_id,
            description=item.description,
            amount_cents=item.amount_cents,
            participant_ids=item.participant_ids,
        )
        next_run = item.next_run_at
        while next_run <= now:
            next_run = advance(next_run, item.frequency)
        item.next_run_at = next_run
        item.last_run_at = now

    db.commit()
    return len(due)
