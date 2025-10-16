from __future__ import annotations

import base64
import os
from functools import lru_cache
from typing import Literal

from pydantic import BaseModel, Field, ValidationError, field_validator
from dotenv import load_dotenv


class Settings(BaseModel):
    database_url: str = Field(alias="DATABASE_URL")
    encryption_key: str | None = Field(default=None, alias="ENCRYPTION_KEY")

    stripe_client_id: str | None = Field(default=None, alias="STRIPE_CLIENT_ID")
    stripe_client_secret: str | None = Field(default=None, alias="STRIPE_CLIENT_SECRET")
    stripe_api_key: str | None = Field(default=None, alias="STRIPE_API_KEY")
    google_client_id: str | None = Field(default=None, alias="GOOGLE_CLIENT_ID")
    google_client_secret: str | None = Field(default=None, alias="GOOGLE_CLIENT_SECRET")
    trello_key: str | None = Field(default=None, alias="TRELLO_KEY")
    trello_token: str | None = Field(default=None, alias="TRELLO_TOKEN")

    app_base_url: str = Field(alias="APP_BASE_URL")
    oauth_redirect_url: str = Field(alias="OAUTH_REDIRECT_URL")
    retention_days: int = Field(default=90, alias="RETENTION_DAYS")
    demo_mode: bool = Field(default=False, alias="DEMO_MODE")

    env: Literal["dev", "prod", "test"] = Field(default="dev")

    # Hints for SQLAlchemy when using SQLite locally
    def engine_options(self) -> dict:
        if self.database_url.startswith("sqlite"):
            return {"connect_args": {"check_same_thread": False}}
        return {}

    @field_validator("encryption_key")
    @classmethod
    def _validate_key(cls, v: str | None) -> str | None:
        if v is None or v == "":
            return None
        try:
            raw = base64.b64decode(v)
        except Exception as exc:  # noqa: BLE001
            raise ValueError("ENCRYPTION_KEY must be base64-encoded 32 bytes") from exc
        if len(raw) != 32:
            raise ValueError("ENCRYPTION_KEY must decode to 32 bytes")
        return v


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    # Load .env for local development if present
    load_dotenv()
    try:
        return Settings.model_validate(os.environ)
    except ValidationError as e:
        raise RuntimeError(f"Invalid configuration: {e}") from e
