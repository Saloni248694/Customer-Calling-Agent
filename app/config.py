
"""Load application settings from the project root .env file."""

import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent


class SettingsError(RuntimeError):
    """Raised when a required configuration value is missing."""


def load_settings():
    load_dotenv(ROOT / ".env", override=True)


def require_env(name: str) -> str:
    load_settings()
    value = os.getenv(name, "").strip()

    if not value:
        raise SettingsError(
            f"{name} is missing. Add it to the project .env file."
        )

    return value


def get_database_url() -> str:
    return require_env("DATABASE_URL")


def get_mongodb_uri() -> str:
    return require_env("MONGODB_URI")


def get_mongo_db_name() -> str:
    load_settings()
    return (
        os.getenv("MONGODB_DATABASE")
        or os.getenv("MONGO_DB")
        or "customer_calling_agent"
    ).strip()


def get_llm_mode() -> str:
    load_settings()
    return os.getenv("LLM_MODE", "mock").strip().lower() or "mock"
