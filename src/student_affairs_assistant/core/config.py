"""Settings via pydantic-settings, validated at startup (Session 2).

Values come from environment variables / `.env`. Invalid values fail
fast at startup with a clear error instead of breaking mid-request.

IMPORTANT: `openai_api_key` is optional. With no key the app uses
the mock provider and everything still runs and tests pass.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Student-Affairs Assistant"
    environment: str = "development"
    log_level: str = "INFO"

    # Optional: empty/missing -> mock provider (no key required).
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    # The ONE timeout bounding an LLM call, in seconds.
    llm_timeout_seconds: float = 30.0

    # Document upload / chunking (Session 4).
    upload_dir: Path = Path("data/uploads")
    max_upload_bytes: int = 2_000_000
    chunk_size: int = 800
    chunk_overlap: int = 120

    @field_validator("log_level")
    @classmethod
    def _valid_log_level(cls, value: str) -> str:
        value = value.upper()
        if value not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError(f"invalid LOG_LEVEL: {value!r}")
        return value

    @field_validator("llm_timeout_seconds")
    @classmethod
    def _valid_timeout(cls, value: float) -> float:
        if not 0 < value <= 120:
            raise ValueError("LLM_TIMEOUT_SECONDS must be in (0, 120]")
        return value

    @field_validator("max_upload_bytes", "chunk_size")
    @classmethod
    def _positive(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("value must be positive")
        return value

    @model_validator(mode="after")
    def _overlap_smaller_than_chunk(self) -> "Settings":
        if not 0 <= self.chunk_overlap < self.chunk_size:
            raise ValueError("chunk_overlap must be >= 0 and < chunk_size")
        return self

    @property
    def use_openai(self) -> bool:
        return bool(self.openai_api_key.strip())


@lru_cache
def get_settings() -> Settings:
    """Validated once; called at startup so bad config fails fast."""
    return Settings()
