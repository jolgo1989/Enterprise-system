from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_name: str = "Enterprise System API"
    environment: str = "development"
    cors_origins: str = "http://localhost:5500,http://127.0.0.1:5500"

    supabase_url: str = ""
    supabase_secret_key: SecretStr = SecretStr("")

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def is_production(self) -> bool:
        return self.environment.strip().lower() == "production"

    def validate_for_environment(self) -> None:
        """In production, refuse to start with settings that would be unsafe or incomplete.

        Messages name the setting, never its value (the secret key must not reach the logs).
        """
        if not self.is_production:
            return

        problems: list[str] = []
        if not self.supabase_url.startswith("https://"):
            problems.append("SUPABASE_URL must be set and start with https://")
        if not self.supabase_secret_key.get_secret_value():
            problems.append("SUPABASE_SECRET_KEY must be set")

        origins = self.cors_origins_list
        if not origins:
            problems.append("CORS_ORIGINS must list the frontend address")
        for origin in origins:
            if origin == "*" or not origin.startswith("https://"):
                problems.append(
                    "CORS_ORIGINS may only contain https:// addresses (no '*')"
                )
                break

        if problems:
            raise RuntimeError("Unsafe production settings: " + "; ".join(problems))

    @property
    def cors_origins_list(self) -> list[str]:
        return [
            origin.strip() for origin in self.cors_origins.split(",") if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
