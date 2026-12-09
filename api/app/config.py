from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SPLITLY_", env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://splitly:splitly@localhost:5432/splitly"
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    bcrypt_rounds: int = 12
    cors_origins: list[str] = ["http://localhost:5173"]
    scheduler_enabled: bool = True
    recurring_poll_seconds: int = 60


settings = Settings()
