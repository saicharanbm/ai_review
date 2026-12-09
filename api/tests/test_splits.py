from app.services.splits import build_shares


def add_percent_expense(client, user, group_id, amount_cents, participants, percentages):
    return client.post(
        f"/groups/{group_id}/expenses",
        json={
            "description": "Rent",
            "amount_cents": amount_cents,
            "participant_ids": [p.id for p in participants],
            "percentages": percentages,
        },
        headers=user.headers,
    )


def test_build_shares_equal_by_default():
    assert build_shares(1000, [1, 2, 3]) == [(1, 334), (2, 333), (3, 333)]


def test_build_shares_by_percentage():
    assert build_shares(10_000, [1, 2], [70, 30]) == [(1, 7000), (2, 3000)]
    assert build_shares(2000, [1, 2, 3], [50, 25, 25]) == [(1, 1000), (2, 500), (3, 500)]


def test_percentage_split_updates_balances(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)

    resp = add_percent_expense(client, alice, group_id, 120_000, [alice, bob], [60, 40])
    assert resp.status_code == 201, resp.text
    assert {s["user_id"]: s["amount_cents"] for s in resp.json()["shares"]} == {alice.id: 72_000, bob.id: 48_000}

    detail = client.get(f"/groups/{group_id}", headers=alice.headers).json()
    assert {m["user_id"]: m["balance_cents"] for m in detail["members"]} == {alice.id: 48_000, bob.id: -48_000}


def test_percentages_must_match_participants(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    assert add_percent_expense(client, alice, group_id, 1000, [alice, bob], [100]).status_code == 422


def test_percentages_cannot_exceed_100(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    assert add_percent_expense(client, alice, group_id, 1000, [alice, bob], [60, 50]).status_code == 422
    assert add_percent_expense(client, alice, group_id, 1000, [alice, bob], [-10, 110]).status_code == 422
