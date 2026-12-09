from datetime import datetime, timedelta, timezone

import jwt

from app.config import settings


def signup_tokens(client, name="alice"):
    resp = client.post(
        "/auth/signup",
        json={"email": f"{name}@example.com", "name": name.title(), "password": "correct-horse-battery"},
    )
    assert resp.status_code == 201
    return resp.json()


def access_token(user_id: int, expired_minutes_ago: int) -> str:
    exp = datetime.now(timezone.utc) - timedelta(minutes=expired_minutes_ago)
    return jwt.encode({"sub": str(user_id), "exp": exp}, settings.jwt_secret, algorithm="HS256")


def test_login_returns_refresh_token(client, make_user):
    alice = make_user("alice")
    resp = client.post("/auth/login", json={"email": alice.email, "password": alice.password})
    assert resp.json()["refresh_token"]


def test_refresh_issues_new_access_token(client):
    tokens = signup_tokens(client)
    resp = client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert resp.status_code == 200
    new_access = resp.json()["access_token"]
    me = client.get("/users/me", headers={"Authorization": f"Bearer {new_access}"})
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"


def test_refresh_token_is_not_an_access_token(client):
    tokens = signup_tokens(client)
    resp = client.get("/users/me", headers={"Authorization": f"Bearer {tokens['refresh_token']}"})
    assert resp.status_code == 401


def test_refresh_rejects_garbage(client):
    assert client.post("/auth/refresh", json={"refresh_token": "nope"}).status_code == 401


def test_refresh_rejects_expired_refresh_token(client, make_user):
    alice = make_user("alice")
    old = jwt.encode(
        {"sub": str(alice.id), "exp": datetime.now(timezone.utc) - timedelta(days=1)},
        settings.refresh_secret,
        algorithm="HS256",
    )
    assert client.post("/auth/refresh", json={"refresh_token": old}).status_code == 401


def test_recently_expired_session_can_upgrade(client, make_user):
    alice = make_user("alice")
    resp = client.post("/auth/refresh", json={"refresh_token": access_token(alice.id, expired_minutes_ago=2)})
    assert resp.status_code == 200
    assert resp.json()["refresh_token"]


def test_old_session_cannot_upgrade(client, make_user):
    alice = make_user("alice")
    resp = client.post("/auth/refresh", json={"refresh_token": access_token(alice.id, expired_minutes_ago=60)})
    assert resp.status_code == 401


def test_refresh_for_unknown_user(client):
    token = jwt.encode(
        {"sub": "4242", "exp": datetime.now(timezone.utc) + timedelta(days=1)},
        settings.refresh_secret,
        algorithm="HS256",
    )
    assert client.post("/auth/refresh", json={"refresh_token": token}).status_code == 401
