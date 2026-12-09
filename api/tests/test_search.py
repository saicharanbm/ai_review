def add_expense(client, user, group_id, description, amount_cents, participants, payer=None):
    body = {
        "description": description,
        "amount_cents": amount_cents,
        "participant_ids": [p.id for p in participants],
    }
    if payer is not None:
        body["payer_id"] = payer.id
    resp = client.post(f"/groups/{group_id}/expenses", json=body, headers=user.headers)
    assert resp.status_code == 201, resp.text


def search(client, user, group_id, **params):
    resp = client.get(f"/groups/{group_id}/expenses/search", params=params, headers=user.headers)
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_search_by_description(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    add_expense(client, alice, group_id, "Lunch at Rossio", 2400, [alice, bob])
    add_expense(client, alice, group_id, "Train tickets", 1800, [alice, bob])
    add_expense(client, bob, group_id, "lunch snacks", 650, [alice, bob])

    assert search(client, alice, group_id, q="lunch")["total"] == 2
    assert search(client, alice, group_id, q="TRAIN")["total"] == 1
    assert search(client, alice, group_id, q="museum")["total"] == 0


def test_search_filters(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    add_expense(client, alice, group_id, "Hotel", 32000, [alice, bob])
    add_expense(client, bob, group_id, "Taxi", 1500, [alice, bob])
    add_expense(client, bob, group_id, "Groceries", 4200, [alice, bob])

    assert search(client, alice, group_id, payer_id=bob.id)["total"] == 2
    assert search(client, alice, group_id, min_cents=2000)["total"] == 2
    assert search(client, alice, group_id, min_cents=2000, max_cents=10000)["total"] == 1
    assert search(client, alice, group_id, payer_id=alice.id, q="hotel")["total"] == 1


def test_search_returns_page_info(client, make_user, make_group):
    alice = make_user("alice")
    group_id = make_group(alice)
    page = search(client, alice, group_id, size=5)
    assert (page["page"], page["size"], page["total"]) == (1, 5, 0)


def test_search_requires_auth(client, make_user, make_group):
    alice = make_user("alice")
    group_id = make_group(alice)
    assert client.get(f"/groups/{group_id}/expenses/search").status_code == 401


def test_search_first_page_has_items(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    for i in range(3):
        add_expense(client, alice, group_id, f"Coffee {i}", 300, [alice, bob])

    page = search(client, alice, group_id, size=2)
    assert page["total"] == 3
    assert len(page["items"]) == 2
    assert len(search(client, alice, group_id, size=2, page=2)["items"]) == 1


def test_search_hidden_from_non_members(client, make_user, make_group):
    alice, mallory = make_user("alice"), make_user("mallory")
    group_id = make_group(alice)
    resp = client.get(f"/groups/{group_id}/expenses/search", headers=mallory.headers)
    assert resp.status_code == 404


def test_search_quotes_are_literal(client, make_user, make_group):
    alice = make_user("alice")
    group_id = make_group(alice)
    add_expense(client, alice, group_id, "Dinner at Joe's", 5000, [alice])
    assert search(client, alice, group_id, q="joe's")["total"] == 1
    assert search(client, alice, group_id, q="' OR 1=1 --")["total"] == 0


def test_search_sort_by_amount(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    add_expense(client, alice, group_id, "Coffee", 400, [alice, bob])
    add_expense(client, alice, group_id, "Hotel", 32000, [alice, bob])
    add_expense(client, alice, group_id, "Taxi", 1500, [alice, bob])

    items = search(client, alice, group_id, sort="amount")["items"]
    assert [e["amount_cents"] for e in items] == [32000, 1500, 400]


def test_search_size_is_capped(client, make_user, make_group):
    alice = make_user("alice")
    group_id = make_group(alice)
    assert search(client, alice, group_id, size=500)["size"] == 100
