import csv
import io

import pytest

from app.models import User


@pytest.fixture
def make_admin(db, make_user):
    def _make(name: str = "root"):
        user = make_user(name)
        row = db.get(User, user.id)
        row.is_admin = True
        db.commit()
        return user

    return _make


def add_expense(client, user, group_id, amount_cents, participants, description):
    resp = client.post(
        f"/groups/{group_id}/expenses",
        json={"description": description, "amount_cents": amount_cents, "participant_ids": [p.id for p in participants]},
        headers=user.headers,
    )
    assert resp.status_code == 201, resp.text


def test_export_group_expenses_csv(client, make_user, make_group, make_admin):
    admin = make_admin()
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    add_expense(client, alice, group_id, 1000, [alice, bob], "Taxi")
    add_expense(client, bob, group_id, 2501, [alice, bob], "Groceries")

    resp = client.get(f"/admin/groups/{group_id}/expenses.csv", headers=admin.headers)
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/csv")
    rows = list(csv.DictReader(io.StringIO(resp.text)))
    assert [(r["description"], r["payer"], r["amount"]) for r in rows] == [
        ("Taxi", "Alice", "10.00"),
        ("Groceries", "Bob", "25.01"),
    ]
    assert rows[1]["split"] == "Alice:12.51;Bob:12.50"


def test_export_requires_admin(client, make_user, make_group):
    alice = make_user("alice")
    group_id = make_group(alice)
    assert client.get(f"/admin/groups/{group_id}/expenses.csv", headers=alice.headers).status_code == 403


def test_export_unknown_group(client, make_admin):
    admin = make_admin()
    assert client.get("/admin/groups/999/expenses.csv", headers=admin.headers).status_code == 404


def test_admin_can_promote_user(client, make_user, make_admin):
    admin = make_admin()
    alice = make_user("alice")
    resp = client.patch(f"/admin/users/{alice.id}", json={"is_admin": True}, headers=admin.headers)
    assert resp.status_code == 200
    assert resp.json()["is_admin"] is True


def test_non_admin_cannot_use_admin_user_endpoint(client, make_user):
    alice, bob = make_user("alice"), make_user("bob")
    resp = client.patch(f"/admin/users/{bob.id}", json={"name": "Robert"}, headers=alice.headers)
    assert resp.status_code == 403
