"""Typed application settings, loaded from the environment / project-root .env.

Every knob the platform needs at runtime lives here so the rest of the code never
reads os.environ directly. See .env.example for documentation of each value.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, computed_field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# repo root = .../SIH26023 ; this file is backend/app/core/config.py
REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # pydantic-settings: later files win — .env must override .env.example
        env_file=(REPO_ROOT / ".env.example", REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Postgres ---
    postgres_user: str = "coalmind"
    postgres_password: str = "coalmind"
    postgres_db: str = "coalmind"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    database_url: str | None = None  # explicit override wins

    # --- MinIO ---
    minio_endpoint: str = "localhost:9000"
    minio_root_user: str = "coalmind"
    minio_root_password: str = "coalmind-secret"
    minio_bucket: str = "coalmind-documents"
    minio_secure: bool = False

    # --- LLM ---
    llm_provider: Literal["ollama", "anthropic", "openrouter"] = "ollama"
    llm_model: str = "mistral"
    ollama_base_url: str = "http://localhost:11434"
    ollama_keep_alive: str = "30m"  # keep the model resident between generations
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-5"
    # hosted fallback via OpenRouter (gated by allow_third_party_api)
    openrouter_api_key: str = ""
    openrouter_model: str = "openai/gpt-4o-mini"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"

    # --- Embeddings ---
    # (Anthropic has no first-party embeddings endpoint; use fastembed on-prem.)
    embed_provider: Literal["fastembed", "ollama"] = "fastembed"
    embed_model: str = "BAAI/bge-small-en-v1.5"
    embed_dim: int = 384

    # --- Data sovereignty ---
    allow_third_party_api: bool = True

    # --- Extraction ---
    confidence_threshold: float = Field(default=0.75, ge=0.0, le=1.0)
    # Tesseract OCR languages (FR-11). "eng+hin" reads mixed Hindi/English scans;
    # falls back to "eng" automatically if a traineddata pack is missing.
    ocr_languages: str = "eng+hin"

    # --- Auth ---
    jwt_secret: str = "dev-only-change-me"
    jwt_access_ttl_min: int = 30
    jwt_refresh_ttl_days: int = 7
    # when false, requests without a valid bearer token act as the seeded data_admin
    # (keeps dev/demo frictionless); set true for a locked-down deployment.
    auth_required: bool = False
    seed_user_password: str = "coalmind"  # dev password for the seeded demo users

    # --- API ---
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: str = "http://localhost:5173"

    @model_validator(mode="after")
    def _reject_default_secrets_when_locked_down(self) -> "Settings":
        # Dev defaults are fine while auth is optional, but a deployment that turns
        # auth on must not keep the public signing key or the known demo password.
        if self.auth_required:
            if self.jwt_secret == "dev-only-change-me":
                raise ValueError("JWT_SECRET must be changed from the dev default when AUTH_REQUIRED=true")
            if self.seed_user_password == "coalmind":
                raise ValueError("SEED_USER_PASSWORD must be changed from the dev default when AUTH_REQUIRED=true")
        return self

    @computed_field  # type: ignore[prop-decorator]
    @property
    def sqlalchemy_url(self) -> str:
        if self.database_url:
            return self.database_url
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
