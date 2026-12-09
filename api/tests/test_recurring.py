from datetime import date, datetime, timedelta, timezone

import pytest

from app.models import Expense, RecurringExpense
from app.services.recurring import advance, first_run_at, run_due


def create_recurring(client, user, group_id, participants, **overrides):
    body = {
        "description": "Rent",
        "amount_cents": 90_000,
        "participant_ids": [p.id for p in participants],
        "frequency": "weekly",
        "start_date": (date.today() - timedelta(days=2)).isoformat(),
    }
    body.update(overrides)
    return client.post(f"/groups/{group_id}/recurring", json=body, headers=user.headers)


def balances(client, user, group_id):
    detail = client.get(f"/groups/{group_id}", headers=user.headers).json()
    return {m["user_id"]: m["balance_cents"] for m in detail["members"]}


def test_first_run_is_nine_utc():
    assert first_run_at(date(2026, 3, 10)) == datetime(2026, 3, 10, 9, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    ("start", "frequency", "expected"),
    [
        (datetime(2026, 3, 10, 9, 0), "weekly", datetime(2026, 3, 17, 9, 0)),
        (datetime(2026, 3, 28, 9, 0), "weekly", datetime(2026, 4, 4, 9, 0)),
        (datetime(2026, 3, 10, 9, 0), "monthly", datetime(2026, 4, 10, 9, 0)),
        (datetime(2026, 12, 15, 9, 0), "monthly", datetime(2027, 1, 15, 9, 0)),
    ],
)
def test_advance(start, frequency, expected):
    assert advance(start, frequency) == expected


def test_advance_rejects_unknown_frequency():
    with pytest.raises(ValueError):
        advance(datetime(2026, 3, 10, 9, 0), "daily")


def test_create_and_list(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    resp = create_recurring(client, alice, group_id, [alice, bob], start_date="2026-03-10", frequency="monthly")
    assert resp.status_code == 201
    body = resp.json()
    assert body["payer_id"] == alice.id
    assert body["participant_ids"] == [alice.id, bob.id]
    assert body["next_run_at"].startswith("2026-03-10T09:00:00")

    listed = client.get(f"/groups/{group_id}/recurring", headers=bob.headers).json()
    assert [r["id"] for r in listed] == [body["id"]]


def test_participants_must_be_members(client, make_user, make_group):
    alice, outsider = make_user("alice"), make_user("outsider")
    group_id = make_group(alice)
    assert create_recurring(client, alice, group_id, [alice, outsider]).status_code == 422


def test_rejects_unknown_frequency(client, make_user, make_group):
    alice = make_user("alice")
    group_id = make_group(alice)
    assert create_recurring(client, alice, group_id, [alice], frequency="daily").status_code == 422


def test_non_member_cannot_list(client, make_user, make_group):
    alice, mallory = make_user("alice"), make_user("mallory")
    group_id = make_group(alice)
    assert client.get(f"/groups/{group_id}/recurring", headers=mallory.headers).status_code == 404


def test_run_due_posts_expense_and_schedules_next(client, db, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    recurring_id = create_recurring(client, alice, group_id, [alice, bob], amount_cents=1001).json()["id"]

    assert run_due(db) == 1

    expenses = db.query(Expense).filter_by(group_id=group_id).all()
    assert [(e.description, e.amount_cents) for e in expenses] == [("Rent", 1001)]
    assert balances(client, alice, group_id) == {alice.id: 500, bob.id: -500}

    db.expire_all()
    item = db.get(RecurringExpense, recurring_id)
    assert item.last_run_at is not None
    assert item.next_run_at > item.last_run_at
    assert item.next_run_at - item.last_run_at <= timedelta(weeks=1)


def test_run_due_is_idempotent_within_a_period(client, db, make_user, make_group):
    alice = make_user("alice")
    group_id = make_group(alice)
    create_recurring(client, alice, group_id, [alice])
    assert run_due(db) == 1
    assert run_due(db) == 0
    assert db.query(Expense).filter_by(group_id=group_id).count() == 1


def test_future_start_is_not_due(client, db, make_user, make_group):
    alice = make_user("alice")
    group_id = make_group(alice)
    create_recurring(client, alice, group_id, [alice], start_date=(date.today() + timedelta(days=3)).isoformat())
    assert run_due(db) == 0


def test_paused_recurring_does_not_run(client, db, make_user, make_group):
    alice = make_user("alice")
    group_id = make_group(alice)
    recurring_id = create_recurring(client, alice, group_id, [alice]).json()["id"]
    resp = client.patch(f"/groups/{group_id}/recurring/{recurring_id}", json={"active": False}, headers=alice.headers)
    assert resp.status_code == 200
    assert resp.json()["active"] is False
    assert run_due(db) == 0


def test_only_creator_or_payer_can_edit(client, make_user, make_group):
    alice, bob, carol = make_user("alice"), make_user("bob"), make_user("carol")
    group_id = make_group(alice, bob, carol)
    recurring_id = create_recurring(client, alice, group_id, [alice, bob, carol], payer_id=bob.id).json()["id"]

    url = f"/groups/{group_id}/recurring/{recurring_id}"
    assert client.patch(url, json={"amount_cents": 5000}, headers=carol.headers).status_code == 403
    assert client.patch(url, json={"amount_cents": 5000}, headers=bob.headers).json()["amount_cents"] == 5000
    assert client.delete(url, headers=carol.headers).status_code == 403
    assert client.delete(url, headers=alice.headers).status_code == 204
    assert client.get(f"/groups/{group_id}/recurring", headers=alice.headers).json() == []
