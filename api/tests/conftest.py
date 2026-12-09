import os

os.environ.setdefault("SPLITLY_JWT_SECRET", "test-secret-not-for-production-0123456789abcdef")
os.environ.setdefault("SPLITLY_DATABASE_URL", "sqlite+pysqlite:///:memory:")
os.environ.setdefault("SPLITLY_BCRYPT_ROUNDS", "4")

from types import SimpleNamespace  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.ratelimit import auth_limiter  # noqa: E402


@pytest.fixture(autouse=True)
def _schema():
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def _reset_rate_limits():
    auth_limiter.reset()


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def make_user(client):
    def _make(name: str = "alice", password: str = "correct-horse-battery"):
        email = f"{name}@example.com"
        resp = client.post("/auth/signup", json={"email": email, "name": name.title(), "password": password})
        assert resp.status_code == 201, resp.text
        headers = {"Authorization": f"Bearer {resp.json()['access_token']}"}
        me = client.get("/users/me", headers=headers).json()
        return SimpleNamespace(id=me["id"], email=email, name=me["name"], password=password, headers=headers)

    return _make


@pytest.fixture
def make_group(client):
    def _make(owner, *members, name: str = "Trip"):
        resp = client.post("/groups", json={"name": name}, headers=owner.headers)
        assert resp.status_code == 201, resp.text
        group_id = resp.json()["id"]
        for member in members:
            r = client.post(f"/groups/{group_id}/members", json={"user_id": member.id}, headers=owner.headers)
            assert r.status_code == 201, r.text
        return group_id

    return _make
