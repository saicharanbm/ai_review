from app.ratelimit import RateLimiter


def signup(client, i, headers=None):
    return client.post(
        "/auth/signup",
        json={"email": f"user{i}@example.com", "name": f"User {i}", "password": "correct-horse-battery"},
        headers=headers,
    )


def test_auth_attempts_are_limited_per_ip(client):
    for i in range(5):
        assert signup(client, i).status_code == 201
    resp = signup(client, 5)
    assert resp.status_code == 429
    assert resp.headers["Retry-After"] == "60"


def test_limit_is_per_client(client):
    for i in range(5):
        assert signup(client, i, headers={"X-Forwarded-For": "203.0.113.7"}).status_code == 201
    assert signup(client, 5, headers={"X-Forwarded-For": "203.0.113.7"}).status_code == 429
    assert signup(client, 6, headers={"X-Forwarded-For": "198.51.100.23"}).status_code == 201


def test_sliding_window(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr("app.ratelimit.time.monotonic", lambda: now[0])
    limiter = RateLimiter(max_requests=2, window_seconds=60)
    assert limiter.hit("k") and limiter.hit("k")
    assert not limiter.hit("k")
    now[0] += 61
    assert limiter.hit("k")
