import pytest
from pydantic import ValidationError

from app.config import MIN_JWT_SECRET_LENGTH, Settings

SECRET = "s" * MIN_JWT_SECRET_LENGTH


def make(**overrides) -> Settings:
    overrides.setdefault("jwt_secret", SECRET)
    return Settings(_env_file=None, **overrides)


def test_defaults():
    settings = make()
    assert settings.jwt_algorithm == "HS256"
    assert settings.access_token_minutes == 30
    assert settings.cors_origins == ["http://localhost:5173"]


def test_jwt_secret_is_required(monkeypatch):
    monkeypatch.delenv("SPLITLY_JWT_SECRET", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_short_jwt_secret_is_rejected():
    with pytest.raises(ValidationError):
        make(jwt_secret="too-short")


@pytest.mark.parametrize("algorithm", ["none", "RS256", "hs256"])
def test_only_hmac_algorithms_allowed(algorithm):
    with pytest.raises(ValidationError):
        make(jwt_algorithm=algorithm)


@pytest.mark.parametrize("rounds", [3, 17])
def test_bcrypt_rounds_bounds(rounds):
    with pytest.raises(ValidationError):
        make(bcrypt_rounds=rounds)


def test_cors_origins_from_comma_separated_env(monkeypatch):
    monkeypatch.setenv("SPLITLY_CORS_ORIGINS", "https://splitly.app, https://staging.splitly.app/ ,")
    assert make().cors_origins == ["https://splitly.app", "https://staging.splitly.app"]


def test_cors_origins_from_json_env(monkeypatch):
    monkeypatch.setenv("SPLITLY_CORS_ORIGINS", '["https://splitly.app"]')
    assert make().cors_origins == ["https://splitly.app"]


def test_wildcard_cors_origin_is_rejected():
    with pytest.raises(ValidationError):
        make(cors_origins=["https://splitly.app", "*"])
    with pytest.raises(ValidationError):
        make(cors_origins="*")
