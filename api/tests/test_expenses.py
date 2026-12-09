def add_expense(client, user, group_id, amount_cents, participants, description="Dinner", payer=None):
    body = {
        "description": description,
        "amount_cents": amount_cents,
        "participant_ids": [p.id for p in participants],
    }
    if payer is not None:
        body["payer_id"] = payer.id
    return client.post(f"/groups/{group_id}/expenses", json=body, headers=user.headers)


def balances(client, user, group_id):
    detail = client.get(f"/groups/{group_id}", headers=user.headers).json()
    return {m["user_id"]: m["balance_cents"] for m in detail["members"]}


def test_equal_split_updates_balances(client, make_user, make_group):
    alice, bob, carol = make_user("alice"), make_user("bob"), make_user("carol")
    group_id = make_group(alice, bob, carol)

    resp = add_expense(client, alice, group_id, 10_000, [alice, bob, carol])
    assert resp.status_code == 201
    assert [s["amount_cents"] for s in resp.json()["shares"]] == [3333, 3333, 3334]

    assert balances(client, alice, group_id) == {alice.id: 6667, bob.id: -3333, carol.id: -3334}


def test_balances_always_sum_to_zero(client, make_user, make_group):
    alice, bob, carol = make_user("alice"), make_user("bob"), make_user("carol")
    group_id = make_group(alice, bob, carol)
    add_expense(client, alice, group_id, 999, [alice, bob, carol])
    add_expense(client, bob, group_id, 1001, [alice, carol])
    add_expense(client, carol, group_id, 5, [alice, bob, carol], payer=carol)
    assert sum(balances(client, alice, group_id).values()) == 0


def test_suggested_transfers_settle_everyone(client, make_user, make_group):
    alice, bob, carol = make_user("alice"), make_user("bob"), make_user("carol")
    group_id = make_group(alice, bob, carol)
    add_expense(client, alice, group_id, 9000, [alice, bob, carol])
    detail = client.get(f"/groups/{group_id}", headers=alice.headers).json()
    transfers = {(t["from_user_id"], t["to_user_id"]): t["amount_cents"] for t in detail["suggested_transfers"]}
    assert transfers == {(bob.id, alice.id): 3000, (carol.id, alice.id): 3000}


def test_participants_must_be_members(client, make_user, make_group):
    alice, outsider = make_user("alice"), make_user("outsider")
    group_id = make_group(alice)
    resp = add_expense(client, alice, group_id, 1000, [alice, outsider])
    assert resp.status_code == 422


def test_amount_must_be_positive(client, make_user, make_group):
    alice = make_user("alice")
    group_id = make_group(alice)
    assert add_expense(client, alice, group_id, 0, [alice]).status_code == 422
    assert add_expense(client, alice, group_id, -500, [alice]).status_code == 422


def test_delete_expense_reverses_balances(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    expense_id = add_expense(client, alice, group_id, 1000, [alice, bob]).json()["id"]

    assert client.delete(f"/groups/{group_id}/expenses/{expense_id}", headers=bob.headers).status_code == 403
    assert client.delete(f"/groups/{group_id}/expenses/{expense_id}", headers=alice.headers).status_code == 204
    assert balances(client, alice, group_id) == {alice.id: 0, bob.id: 0}


def test_list_expenses_paginates(client, make_user, make_group):
    alice = make_user("alice")
    group_id = make_group(alice)
    for i in range(5):
        add_expense(client, alice, group_id, 100 + i, [alice], description=f"Item {i}")

    page = client.get(f"/groups/{group_id}/expenses?limit=2&offset=0", headers=alice.headers).json()
    assert page["total"] == 5
    assert [e["description"] for e in page["items"]] == ["Item 4", "Item 3"]

    page = client.get(f"/groups/{group_id}/expenses?limit=2&offset=4", headers=alice.headers).json()
    assert [e["description"] for e in page["items"]] == ["Item 0"]

    assert client.get(f"/groups/{group_id}/expenses?limit=1000", headers=alice.headers).status_code == 422
