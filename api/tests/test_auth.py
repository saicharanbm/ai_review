from datetime import datetime, timedelta, timezone

import jwt

from app.config import settings


def test_signup_and_me(client, make_user):
    alice = make_user("alice")
    resp = client.get("/users/me", headers=alice.headers)
    assert resp.status_code == 200
    assert resp.json() == {"id": alice.id, "email": "alice@example.com", "name": "Alice"}


def test_signup_rejects_duplicate_email(client, make_user):
    make_user("alice")
    resp = client.post(
        "/auth/signup", json={"email": "ALICE@example.com", "name": "Other", "password": "another-password"}
    )
    assert resp.status_code == 409


def test_login(client, make_user):
    alice = make_user("alice")
    resp = client.post("/auth/login", json={"email": "Alice@Example.com", "password": alice.password})
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    assert client.get("/users/me", headers={"Authorization": f"Bearer {token}"}).status_code == 200


def test_login_wrong_password(client, make_user):
    make_user("alice")
    resp = client.post("/auth/login", json={"email": "alice@example.com", "password": "wrong-password"})
    assert resp.status_code == 401


def test_requires_token(client):
    assert client.get("/users/me").status_code == 401
    assert client.get("/users/me", headers={"Authorization": "Bearer not-a-jwt"}).status_code == 401


def test_rejects_expired_and_forged_tokens(client, make_user):
    alice = make_user("alice")
    expired = jwt.encode(
        {"sub": str(alice.id), "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        settings.jwt_secret,
        algorithm="HS256",
    )
    forged = jwt.encode(
        {"sub": str(alice.id), "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        "some-other-secret-that-is-long-enough-0123456789",
        algorithm="HS256",
    )
    for token in (expired, forged):
        assert client.get("/users/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_update_me(client, make_user):
    alice = make_user("alice")
    resp = client.patch("/users/me", json={"name": "Alice B"}, headers=alice.headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == "Alice B"


def test_update_me_email_conflict(client, make_user):
    alice = make_user("alice")
    make_user("bob")
    resp = client.patch("/users/me", json={"email": "bob@example.com"}, headers=alice.headers)
    assert resp.status_code == 409
