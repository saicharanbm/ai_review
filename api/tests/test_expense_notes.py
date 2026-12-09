from tests.test_expenses import add_expense, balances


def test_create_with_notes(client, make_user, make_group):
    alice = make_user("alice")
    group_id = make_group(alice)
    resp = client.post(
        f"/groups/{group_id}/expenses",
        json={"description": "Hotel", "amount_cents": 20000, "participant_ids": [alice.id], "notes": "**2 nights**"},
        headers=alice.headers,
    )
    assert resp.status_code == 201
    assert resp.json()["notes"] == "**2 nights**"


def test_update_notes(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    expense_id = add_expense(client, alice, group_id, 1000, [alice, bob]).json()["id"]

    resp = client.patch(
        f"/groups/{group_id}/expenses/{expense_id}", json={"notes": "Receipt in email"}, headers=alice.headers
    )
    assert resp.status_code == 200
    assert resp.json()["notes"] == "Receipt in email"

    resp = client.patch(f"/groups/{group_id}/expenses/{expense_id}", json={"notes": ""}, headers=alice.headers)
    assert resp.json()["notes"] is None


def test_update_amount_rebalances(client, make_user, make_group):
    alice, bob, carol = make_user("alice"), make_user("bob"), make_user("carol")
    group_id = make_group(alice, bob, carol)
    expense_id = add_expense(client, alice, group_id, 3000, [alice, bob, carol]).json()["id"]

    resp = client.patch(
        f"/groups/{group_id}/expenses/{expense_id}", json={"amount_cents": 4000}, headers=alice.headers
    )
    assert resp.status_code == 200
    assert [s["amount_cents"] for s in resp.json()["shares"]] == [1334, 1333, 1333]
    assert balances(client, alice, group_id) == {alice.id: 2666, bob.id: -1333, carol.id: -1333}


def test_only_payer_can_update(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    expense_id = add_expense(client, alice, group_id, 1000, [alice, bob]).json()["id"]
    resp = client.patch(f"/groups/{group_id}/expenses/{expense_id}", json={"notes": "mine now"}, headers=bob.headers)
    assert resp.status_code == 403
