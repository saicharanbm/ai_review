def add_expense(client, user, group_id, amount_cents, participants):
    resp = client.post(
        f"/groups/{group_id}/expenses",
        json={"description": "Dinner", "amount_cents": amount_cents, "participant_ids": [p.id for p in participants]},
        headers=user.headers,
    )
    assert resp.status_code == 201, resp.text


def settle(client, user, group_id, to_user, amount_cents, **extra):
    return client.post(
        f"/groups/{group_id}/settlements",
        json={"to_user_id": to_user.id, "amount_cents": amount_cents, **extra},
        headers=user.headers,
    )


def group_detail(client, user, group_id):
    return client.get(f"/groups/{group_id}", headers=user.headers).json()


def test_settling_up_clears_balances(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    add_expense(client, alice, group_id, 5000, [alice, bob])

    resp = settle(client, bob, group_id, alice, 2500)
    assert resp.status_code == 201, resp.text
    assert resp.json()["from_user_id"] == bob.id

    detail = group_detail(client, alice, group_id)
    assert {m["user_id"]: m["balance_cents"] for m in detail["members"]} == {alice.id: 0, bob.id: 0}
    assert detail["suggested_transfers"] == []


def test_partial_settlement(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    add_expense(client, alice, group_id, 5000, [alice, bob])
    settle(client, bob, group_id, alice, 1000)

    detail = group_detail(client, alice, group_id)
    assert detail["suggested_transfers"] == [{"from_user_id": bob.id, "to_user_id": alice.id, "amount_cents": 1500}]


def test_record_on_behalf_of_someone_else(client, make_user, make_group):
    alice, bob, carol = make_user("alice"), make_user("bob"), make_user("carol")
    group_id = make_group(alice, bob, carol)
    add_expense(client, alice, group_id, 9000, [alice, bob, carol])

    resp = settle(client, alice, group_id, alice, 3000, from_user_id=carol.id)
    assert resp.status_code == 201
    balances = {m["user_id"]: m["balance_cents"] for m in group_detail(client, alice, group_id)["members"]}
    assert balances == {alice.id: 3000, bob.id: -3000, carol.id: 0}


def test_list_settlements(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    settle(client, bob, group_id, alice, 100)
    settle(client, bob, group_id, alice, 200)
    items = client.get(f"/groups/{group_id}/settlements", headers=alice.headers).json()
    assert [s["amount_cents"] for s in items] == [200, 100]


def test_settlement_requires_members(client, make_user, make_group):
    alice, outsider = make_user("alice"), make_user("outsider")
    group_id = make_group(alice)
    assert settle(client, alice, group_id, outsider, 100).status_code == 422
    assert settle(client, outsider, group_id, alice, 100).status_code == 404
