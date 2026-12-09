from datetime import datetime, timedelta, timezone

from app.models import GroupInvite
from app.services.invites import MAX_PENDING_INVITES

WRONG_TOKEN = "not-the-real-invite-token"  # noqa: S105


def create_invite(client, user, group_id):
    resp = client.post(f"/groups/{group_id}/invites", headers=user.headers)
    assert resp.status_code == 201, resp.text
    return resp.json()


def accept(client, user, invite, token=None):
    return client.post(
        f"/invites/{invite['id']}/accept", json={"token": token or invite["token"]}, headers=user.headers
    )


def member_ids(client, user, group_id):
    return [m["user_id"] for m in client.get(f"/groups/{group_id}", headers=user.headers).json()["members"]]


def test_invite_and_accept(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice)
    invite = create_invite(client, alice, group_id)
    assert len(invite["token"]) >= 40

    resp = accept(client, bob, invite)
    assert resp.status_code == 200
    assert resp.json()["id"] == group_id
    assert member_ids(client, alice, group_id) == [alice.id, bob.id]


def test_invite_is_single_use(client, make_user, make_group):
    alice, bob, carol = make_user("alice"), make_user("bob"), make_user("carol")
    group_id = make_group(alice)
    invite = create_invite(client, alice, group_id)
    assert accept(client, bob, invite).status_code == 200
    assert accept(client, carol, invite).status_code == 410
    assert carol.id not in member_ids(client, alice, group_id)


def test_wrong_token_is_not_found(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice)
    invite = create_invite(client, alice, group_id)
    assert accept(client, bob, invite, token=WRONG_TOKEN).status_code == 404
    assert accept(client, bob, {"id": 9999, "token": invite["token"]}).status_code == 404
    assert accept(client, bob, invite).status_code == 200


def test_expired_invite(client, db, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice)
    invite = create_invite(client, alice, group_id)
    row = db.get(GroupInvite, invite["id"])
    row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db.commit()
    assert accept(client, bob, invite).status_code == 410


def test_existing_member_does_not_consume_invite(client, make_user, make_group):
    alice, bob, carol = make_user("alice"), make_user("bob"), make_user("carol")
    group_id = make_group(alice, bob)
    invite = create_invite(client, alice, group_id)
    assert accept(client, bob, invite).status_code == 409
    assert accept(client, carol, invite).status_code == 200


def test_only_members_can_invite(client, make_user, make_group):
    alice, mallory = make_user("alice"), make_user("mallory")
    group_id = make_group(alice)
    assert client.post(f"/groups/{group_id}/invites", headers=mallory.headers).status_code == 404
    assert client.get(f"/groups/{group_id}/invites", headers=mallory.headers).status_code == 404


def test_list_pending_hides_tokens_and_used_invites(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    group_id = make_group(alice)
    used = create_invite(client, alice, group_id)
    pending = create_invite(client, alice, group_id)
    accept(client, bob, used)

    listed = client.get(f"/groups/{group_id}/invites", headers=alice.headers).json()
    assert [i["id"] for i in listed] == [pending["id"]]
    assert "token" not in listed[0]


def test_revoke(client, make_user, make_group):
    alice, bob, carol = make_user("alice"), make_user("bob"), make_user("carol")
    group_id = make_group(alice, bob)
    invite = create_invite(client, alice, group_id)
    url = f"/groups/{group_id}/invites/{invite['id']}"
    assert client.delete(url, headers=bob.headers).status_code == 403
    assert client.delete(url, headers=alice.headers).status_code == 204
    assert accept(client, carol, invite).status_code == 404


def test_pending_invite_limit(client, make_user, make_group):
    alice = make_user("alice")
    group_id = make_group(alice)
    for _ in range(MAX_PENDING_INVITES):
        create_invite(client, alice, group_id)
    assert client.post(f"/groups/{group_id}/invites", headers=alice.headers).status_code == 429
