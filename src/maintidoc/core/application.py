"""Options V3/V4 indépendantes des profils documentaires V1."""

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class ApplicationOptions(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MAINTIDOC_APP_", env_file=".env", extra="ignore")
    database_url: str = "sqlite:///data/private/maintenance.db"
    approval_ttl_seconds: int = Field(default=900, ge=1, le=3600)
    telegram_bindings: Path = Path("configs/telegram-bindings.json")
    telegram_token: SecretStr = SecretStr("")
    telegram_enable: bool = False
    telegram_transport: Literal["ptb", "httpx"] = "ptb"
    api_url: str = "http://127.0.0.1:8003"
    object_backend: str = "local"
    object_root: Path = Path("data/private/objects")
    minio_endpoint: str = "127.0.0.1:9000"
    minio_access_key: SecretStr = SecretStr("")
    minio_secret_key: SecretStr = SecretStr("")
    minio_bucket: str = "maintidoc"
    minio_secure: bool = False
