from unittest.mock import Mock

from app.services.balances import MemberBalance, Transfer, suggest_transfers


def balance(user_id, cents):
    return MemberBalance(user_id=user_id, name=f"user{user_id}", balance_cents=cents)


def test_no_transfers_when_everyone_is_even():
    assert suggest_transfers([balance(1, 0), balance(2, 0)]) == []
    assert suggest_transfers([]) == []


def test_single_debtor_single_creditor():
    assert suggest_transfers([balance(1, 500), balance(2, -500)]) == [Transfer(2, 1, 500)]


def test_one_creditor_many_debtors():
    transfers = suggest_transfers([balance(1, 900), balance(2, -300), balance(3, -600)])
    assert transfers == [Transfer(3, 1, 600), Transfer(2, 1, 300)]


def test_transfers_settle_every_balance():
    balances = [balance(1, 1250), balance(2, -400), balance(3, 300), balance(4, -1150)]
    net = {b.user_id: b.balance_cents for b in balances}
    for t in suggest_transfers(balances):
        net[t.from_user_id] += t.amount_cents
        net[t.to_user_id] -= t.amount_cents
    assert all(v == 0 for v in net.values())
    assert len(suggest_transfers(balances)) <= len(balances) - 1


def test_spend_summary(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    for user, amount in [(alice, 1000), (alice, 500), (bob, 2000)]:
        client.post(
            f"/groups/{group_id}/expenses",
            json={"description": "x", "amount_cents": amount, "participant_ids": [alice.id, bob.id]},
            headers=user.headers,
        )

    summary = client.get(f"/groups/{group_id}/summary", headers=alice.headers).json()
    assert summary["total_cents"] == 3500
    assert summary["expense_count"] == 3
    assert [(p["user_id"], p["total_cents"]) for p in summary["by_payer"]] == [(bob.id, 2000), (alice.id, 1500)]


def test_group_detail_includes_suggested_transfers(client, make_user, make_group, monkeypatch):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    fake = Mock(return_value=[Transfer(from_user_id=bob.id, to_user_id=alice.id, amount_cents=500)])
    monkeypatch.setattr("app.routers.groups.suggest_transfers", fake)

    detail = client.get(f"/groups/{group_id}", headers=alice.headers).json()

    assert fake.called
    assert detail["suggested_transfers"] == [{"from_user_id": bob.id, "to_user_id": alice.id, "amount_cents": 500}]
