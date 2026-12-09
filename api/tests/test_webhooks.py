import json
from types import SimpleNamespace

import pytest
import requests

from app.services import webhooks
from app.services.webhooks import sign, verify_signature


@pytest.fixture
def sent(monkeypatch):
    calls = []

    def fake_post(url, data=None, headers=None, **kwargs):
        calls.append(SimpleNamespace(url=url, body=data, headers=headers))
        return SimpleNamespace(ok=True, status_code=200)

    monkeypatch.setattr(webhooks.requests, "post", fake_post)
    return calls


@pytest.fixture
def group(client, make_user, make_group):
    alice, bob = make_user("alice"), make_user("bob")
    return alice, bob, make_group(alice, bob)


def set_webhook(client, user, group_id, url="https://hooks.example.com/splitly"):
    return client.put(f"/groups/{group_id}/webhook", json={"url": url}, headers=user.headers)


def test_set_webhook_returns_secret(client, group):
    alice, _, group_id = group
    resp = set_webhook(client, alice, group_id)
    assert resp.status_code == 200
    assert resp.json()["url"] == "https://hooks.example.com/splitly"
    assert len(resp.json()["secret"]) == 64


def test_rejects_invalid_url(client, group):
    alice, _, group_id = group
    assert set_webhook(client, alice, group_id, url="not a url").status_code == 422
    assert set_webhook(client, alice, group_id, url="ftp://example.com/hook").status_code == 422


def test_expense_created_is_delivered_and_signed(client, group, sent):
    alice, bob, group_id = group
    secret = set_webhook(client, alice, group_id).json()["secret"]
    resp = client.post(
        f"/groups/{group_id}/expenses",
        json={"description": "Taxi", "amount_cents": 2400, "participant_ids": [alice.id, bob.id]},
        headers=alice.headers,
    )
    assert resp.status_code == 201

    assert len(sent) == 1
    call = sent[0]
    assert call.url == "https://hooks.example.com/splitly"
    assert call.headers["X-Splitly-Event"] == "expense.created"
    assert verify_signature(secret, call.body, call.headers["X-Splitly-Signature"])
    event = json.loads(call.body)
    assert event["data"]["description"] == "Taxi"


def test_no_delivery_without_webhook(client, group, sent):
    alice, bob, group_id = group
    client.post(
        f"/groups/{group_id}/expenses",
        json={"description": "Taxi", "amount_cents": 2400, "participant_ids": [alice.id, bob.id]},
        headers=alice.headers,
    )
    assert sent == []


def test_delivery_retries_then_gives_up(monkeypatch):
    attempts = []

    def flaky_post(url, data=None, headers=None, **kwargs):
        attempts.append(url)
        raise requests.ConnectionError("connection refused")

    monkeypatch.setattr(webhooks.requests, "post", flaky_post)
    assert webhooks.deliver("https://hooks.example.com/x", "s3cret", "ping", {}) is False
    assert len(attempts) == webhooks.MAX_ATTEMPTS


def test_test_endpoint(client, group, sent):
    alice, _, group_id = group
    assert client.post(f"/groups/{group_id}/webhook/test", headers=alice.headers).status_code == 404
    set_webhook(client, alice, group_id)
    resp = client.post(f"/groups/{group_id}/webhook/test", headers=alice.headers)
    assert resp.json() == {"delivered": True}
    assert sent[0].headers["X-Splitly-Event"] == "ping"


def test_verify_endpoint(client, group):
    alice, _, group_id = group
    secret = set_webhook(client, alice, group_id).json()["secret"]
    body = '{"event":"ping","data":{}}'
    good = client.post(
        f"/groups/{group_id}/webhook/verify",
        json={"body": body, "signature": sign(secret, body.encode())},
        headers=alice.headers,
    )
    bad = client.post(
        f"/groups/{group_id}/webhook/verify",
        json={"body": body, "signature": "sha256=deadbeef"},
        headers=alice.headers,
    )
    assert good.json() == {"valid": True}
    assert bad.json() == {"valid": False}


def test_delete_webhook(client, group, sent):
    alice, _, group_id = group
    set_webhook(client, alice, group_id)
    assert client.delete(f"/groups/{group_id}/webhook", headers=alice.headers).status_code == 204
    assert client.post(f"/groups/{group_id}/webhook/test", headers=alice.headers).status_code == 404


def test_non_member_cannot_configure(client, group, make_user):
    _, _, group_id = group
    mallory = make_user("mallory")
    assert set_webhook(client, mallory, group_id).status_code == 404
