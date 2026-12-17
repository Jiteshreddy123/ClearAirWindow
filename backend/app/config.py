"""Application configuration for Clear Air Window."""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Runtime settings loaded from .env."""

    app_name: str = "Clear Air Window API"
    app_env: str = "development"
    cors_origins: str = "http://localhost:3000"
    sqlite_db_path: str = "data/clearair.db"

    # Strands Agents LLM provider
    llm_provider: str = "gemini"  # "gemini" | "mock"
    llm_api_key: str = ""
    llm_model_id: str = "gemini-3.5-flash-lite"

    model_config = SettingsConfigDict(
        env_file=(str(REPO_ROOT / ".env"), str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def resolved_db_path(self) -> Path:
        p = Path(self.sqlite_db_path)
        return p if p.is_absolute() else BACKEND_DIR / p

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


def get_settings() -> Settings:
    """Return fresh settings instance so .env edits take effect immediately."""
    return Settings()
