from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Required: the app refuses to start without it
    database_url: str

    # Optional for now; we'll need it when we reach the LLM nodes
    anthropic_api_key: SecretStr | None = None

    fit_threshold: int = Field(default=75, ge=0, le=100)
    poll_interval_minutes: int = Field(default=10, ge=1)

    greenhouse_slugs: list[str] = []
    lever_slugs: list[str] = []
    ashby_slugs: list[str] = []

    llm_provider: Literal["anthropic", "ollama"] = "ollama"

    ollama_model: str = "qwen3:8b"
    ollama_base_url: str = "http://localhost:11434"
    anthropic_model: str = "claude-haiku-5-5"

    master_resume_path: Path = Path("master_resume.json")


@lru_cache
def get_settings() -> Settings:
    return Settings()