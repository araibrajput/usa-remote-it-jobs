from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str = "sqlite:///./jobintel.db"
    redis_url: str = "redis://localhost:6379/0"
    secret_key: str = "development-only-change-me"
    api_cors_origins: str = "http://localhost:3000"
    collection_hours_utc: str = "7,13,19"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
