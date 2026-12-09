from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SPLITLY_", env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://splitly:splitly@localhost:5432/splitly"
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    refresh_secret: str = "dev-refresh-secret"
    refresh_token_days: int = 14
    legacy_session_grace_minutes: int = 10
    bcrypt_rounds: int = 12
    cors_origins: list[str] = ["http://localhost:5173"]


settings = Settings()
