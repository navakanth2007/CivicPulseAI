"""
Application configuration.

Reads everything from environment variables / a local .env file via
pydantic-settings. See backend/.env.example for the full list of
supported variables and sane defaults for local/demo development.
"""
from functools import lru_cache
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )

    # --- App ---
    APP_ENV: str = "development"  # development | production
    APP_NAME: str = "CivicPulse AI"
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # --- Database ---
    DATABASE_URL: str = "postgresql+psycopg://civicpulse:civicpulse@localhost:5432/civicpulse"

    # --- Auth / JWT ---
    JWT_SECRET: str = "dev-secret-change-me"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24
    MAGIC_LINK_EXPIRE_MINUTES: int = 10

    # --- Provider selection (each: "mock" | "azure") ---
    LLM_PROVIDER: str = "mock"
    EMBEDDING_PROVIDER: str = "mock"
    SPEECH_PROVIDER: str = "mock"
    VISION_PROVIDER: str = "mock"
    AUTH_PROVIDER: str = "mock"
    STORAGE_PROVIDER: str = "mock"
    MAPS_PROVIDER: str = "mock"

    # --- Local storage (mock blob provider) ---
    STORAGE_LOCAL_DIR: str = "storage_data"
    MEDIA_URL_PREFIX: str = "/media"

    # --- Azure OpenAI (LLM + embeddings) ---
    AZURE_OPENAI_ENDPOINT: str = ""
    AZURE_OPENAI_API_KEY: str = ""
    AZURE_OPENAI_DEPLOYMENT: str = ""
    AZURE_OPENAI_EMBEDDING_DEPLOYMENT: str = ""
    AZURE_OPENAI_API_VERSION: str = "2024-02-15-preview"

    # --- Azure Speech ---
    AZURE_SPEECH_KEY: str = ""
    AZURE_SPEECH_REGION: str = ""

    # --- Azure Vision ---
    AZURE_VISION_ENDPOINT: str = ""
    AZURE_VISION_KEY: str = ""

    # --- Azure Blob Storage ---
    AZURE_STORAGE_CONNECTION_STRING: str = ""
    AZURE_STORAGE_CONTAINER: str = "civicpulse"

    # --- Google OAuth ---
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/oauth/google/callback"

    # --- Microsoft OAuth ---
    MICROSOFT_CLIENT_ID: str = ""
    MICROSOFT_CLIENT_SECRET: str = ""
    MICROSOFT_TENANT_ID: str = "common"
    MICROSOFT_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/oauth/microsoft/callback"

    FRONTEND_URL: str = "http://localhost:5173"

    # --- SMTP (magic-link email delivery) ---
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = ""
    SMTP_USE_TLS: bool = True

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def is_development(self) -> bool:
        return self.APP_ENV.lower() == "development"

    @property
    def email_enabled(self) -> bool:
        return bool(self.SMTP_HOST and self.SMTP_USERNAME and self.SMTP_PASSWORD)

    @property
    def smtp_from_address(self) -> str:
        return self.SMTP_FROM_EMAIL or self.SMTP_USERNAME


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
