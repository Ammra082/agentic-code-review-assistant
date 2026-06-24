"""
Configuration management — reads environment variables with validation.
All settings are loaded once at startup via the `settings` singleton.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Resolve the .env file path relative to this file's location so it works
    # regardless of which directory uvicorn is launched from.
    _env_file: Path = Path(__file__).resolve().parent.parent.parent.parent / ".env"

    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).resolve().parent.parent.parent.parent / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── GitHub ───────────────────────────────────────────────────────────────
    github_token: str = Field(..., description="GitHub personal access token")
    github_username: str = Field(..., description="GitHub account username")

    # ── Groq LLM ─────────────────────────────────────────────────────────────
    groq_api_key: str = Field(..., description="Groq API key")
    groq_model: str = Field("llama-3.3-70b-versatile", description="Groq model ID")

    # ── Server ────────────────────────────────────────────────────────────────
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    cors_origins: str = "http://localhost:3000"

    # ── Database ──────────────────────────────────────────────────────────────
    database_url: str = "sqlite:///./data/jobs.db"

    # ── Workspace ─────────────────────────────────────────────────────────────
    workspace_dir: str = "./workspace"
    temp_repos_dir: str = "./workspace/temp_repos"
    jobs_dir: str = "./workspace/jobs"

    # ── Git Author ────────────────────────────────────────────────────────────
    git_author_name: str = "Agentic Code Review Bot"
    git_author_email: str = "bot@agentic-review.dev"

    # ── Logging ───────────────────────────────────────────────────────────────
    log_level: str = "INFO"

    # ── Analysis Limits ───────────────────────────────────────────────────────
    max_file_size_kb: int = 500
    max_files_per_repo: int = 300
    max_functions_per_job: int = 100

    # ── Computed properties ───────────────────────────────────────────────────
    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",")]

    @property
    def temp_repos_path(self) -> Path:
        return Path(self.temp_repos_dir)

    @property
    def jobs_path(self) -> Path:
        return Path(self.jobs_dir)

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        upper = v.upper()
        if upper not in allowed:
            raise ValueError(f"log_level must be one of {allowed}")
        return upper


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached application settings singleton."""
    return Settings()


# Module-level alias for convenience
settings = get_settings()
