def test_create_and_list_groups(client, make_user):
    alice = make_user("alice")
    resp = client.post("/groups", json={"name": "Lisbon"}, headers=alice.headers)
    assert resp.status_code == 201
    groups = client.get("/groups", headers=alice.headers).json()
    assert [(g["name"], g["my_balance_cents"]) for g in groups] == [("Lisbon", 0)]


def test_add_member(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    detail = client.get(f"/groups/{group_id}", headers=bob.headers).json()
    assert [m["user_id"] for m in detail["members"]] == [alice.id, bob.id]


def test_add_member_twice_conflicts(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    resp = client.post(f"/groups/{group_id}/members", json={"user_id": bob.id}, headers=alice.headers)
    assert resp.status_code == 409


def test_add_unknown_user(client, make_user, make_group):
    alice = make_user("alice")
    group_id = make_group(alice)
    resp = client.post(f"/groups/{group_id}/members", json={"user_id": 9999}, headers=alice.headers)
    assert resp.status_code == 404


def test_non_member_cannot_see_group(client, make_user, make_group):
    alice, mallory = make_user("alice"), make_user("mallory")
    group_id = make_group(alice)
    assert client.get(f"/groups/{group_id}", headers=mallory.headers).status_code == 404
    assert client.get(f"/groups/{group_id}/expenses", headers=mallory.headers).status_code == 404
    resp = client.post(f"/groups/{group_id}/members", json={"user_id": mallory.id}, headers=mallory.headers)
    assert resp.status_code == 404
