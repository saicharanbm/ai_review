from app.routers import groups as groups_router


def count_balance_queries(monkeypatch):
    calls = []
    real = groups_router.group_balances

    def counting(db, group_id):
        calls.append(group_id)
        return real(db, group_id)

    monkeypatch.setattr(groups_router, "group_balances", counting)
    return calls


def test_group_detail_is_cached(client, make_user, make_group, monkeypatch):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    calls = count_balance_queries(monkeypatch)

    first = client.get(f"/groups/{group_id}", headers=alice.headers)
    second = client.get(f"/groups/{group_id}", headers=alice.headers)

    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    assert calls == [group_id]


def test_adding_member_refreshes_group(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice)
    assert len(client.get(f"/groups/{group_id}", headers=alice.headers).json()["members"]) == 1

    client.post(f"/groups/{group_id}/members", json={"user_id": bob.id}, headers=alice.headers)
    members = client.get(f"/groups/{group_id}", headers=alice.headers).json()["members"]
    assert [m["user_id"] for m in members] == [alice.id, bob.id]


def test_my_balance(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    client.post(
        f"/groups/{group_id}/expenses",
        json={"description": "Lunch", "amount_cents": 3000, "participant_ids": [alice.id, bob.id]},
        headers=alice.headers,
    )
    assert client.get(f"/groups/{group_id}", headers=alice.headers).json()["my_balance_cents"] == 1500


def test_cache_does_not_bypass_membership(client, make_user, make_group):
    alice, mallory = make_user("alice"), make_user("mallory")
    group_id = make_group(alice)
    assert client.get(f"/groups/{group_id}", headers=alice.headers).status_code == 200
    assert client.get(f"/groups/{group_id}", headers=mallory.headers).status_code == 404
