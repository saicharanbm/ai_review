def create(client, user, group_id, **extra):
    body = {"description": "Hotel", "amount_cents": 12000, "participant_ids": [user.id], **extra}
    return client.post(f"/groups/{group_id}/expenses", json=body, headers=user.headers)


def test_currency_defaults_to_usd(client, make_user, make_group):
    alice = make_user("alice")
    group_id = make_group(alice)
    resp = create(client, alice, group_id)
    assert resp.status_code == 201
    assert resp.json()["currency"] == "USD"
    assert resp.json()["amount_cents"] == 12000


def test_expense_in_other_currency(client, make_user, make_group):
    alice = make_user("alice")
    group_id = make_group(alice)
    assert create(client, alice, group_id, currency="EUR").status_code == 201
    page = client.get(f"/groups/{group_id}/expenses", headers=alice.headers).json()
    assert [(e["amount_cents"], e["currency"]) for e in page["items"]] == [(12000, "EUR")]


def test_rejects_unsupported_currency(client, make_user, make_group):
    alice = make_user("alice")
    group_id = make_group(alice)
    assert create(client, alice, group_id, currency="usd").status_code == 422
    assert create(client, alice, group_id, currency="XYZ").status_code == 422
