from app.models import User
from app.services.users import get_user_by_id


def test_delete_me(client, make_user):
    alice = make_user("alice")
    assert client.delete("/users/me", headers=alice.headers).status_code == 204
    assert client.get("/users/me", headers=alice.headers).status_code == 401


def test_deleted_user_is_kept_in_database(client, db, make_user):
    alice = make_user("alice")
    client.delete("/users/me", headers=alice.headers)
    row = db.get(User, alice.id)
    assert row is not None
    assert row.deleted_at is not None
    assert get_user_by_id(db, alice.id) is None


def test_get_user_by_id_missing(db):
    assert get_user_by_id(db, 12345) is None


def test_cannot_add_deleted_user_to_group(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice)
    client.delete("/users/me", headers=bob.headers)
    resp = client.post(f"/groups/{group_id}/members", json={"user_id": bob.id}, headers=alice.headers)
    assert resp.status_code == 404


def test_deleted_member_stays_in_group_history(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice, bob)
    client.delete("/users/me", headers=bob.headers)
    detail = client.get(f"/groups/{group_id}", headers=alice.headers).json()
    assert [m["user_id"] for m in detail["members"]] == [alice.id, bob.id]
