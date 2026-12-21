"""Application configuration for PMML."""
import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./pmml.db"
    secret_key: str = os.getenv("SECRET_KEY", "dev-secret-key-change-me")
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24
    uploads_dir: str = "uploads"

    class Config:
        env_file = ".env"


settings = Settings()
