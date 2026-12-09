"""Configuration locale typée ; aucun chargement de modèle ni connexion réseau."""

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Variables MAINTIDOC_* ; exécuter les commandes depuis la racine du projet."""

    model_config = SettingsConfigDict(
        env_prefix="MAINTIDOC_", env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    environment: Literal["development", "test", "production"] = "development"
    profile: Literal["academic", "light"] = "academic"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)
    data_dir: Path = Path("data")
    ollama_base_url: str = "http://127.0.0.1:11434"
    llm_model: str = "qwen2.5:3b"
    embedding_model: str = "BAAI/bge-m3"
    embedding_device: Literal["cpu"] = "cpu"
    embedding_batch_size: int = Field(default=1, ge=1, le=4)
    embedding_max_tokens: int = Field(default=512, ge=32, le=8192)
    embedding_dimension: int = Field(default=1024, ge=1)
    embedding_revision: str = "5617a9f61b028005a4858fdac845db406aefb181"
    qdrant_url: str = "http://127.0.0.1:6333"
    qdrant_local_path: Path | None = None
    qdrant_collection: str = "maintidoc_text_v1"
    postgres_dsn: SecretStr = SecretStr("")
    minio_endpoint: str = "127.0.0.1:9000"
    minio_access_key: SecretStr = SecretStr("")
    minio_secret_key: SecretStr = SecretStr("")
    minio_secure: bool = False
    mlflow_tracking_uri: str = "sqlite:///artifacts/mlflow.db"
    telegram_bot_token: SecretStr = SecretStr("")
    require_ticket_approval: Literal[True] = True
    users_file: Path = Path("configs/demo-users.json")
    embedding_cache: Path = Path("models/bge-m3")
    chunk_tokens: int = Field(default=384, ge=32, le=480)
    chunk_overlap: int = Field(default=64, ge=0, le=128)
    retrieval_k: int = Field(default=4, ge=1, le=8)
    retrieval_min_score: float = Field(default=0.45, ge=0, le=1)
    max_pdf_bytes: int = Field(default=20 * 1024 * 1024, ge=1024)
    max_pdf_pages: int = Field(default=100, ge=1, le=1000)
    ocr_enabled: bool = False
    ocr_language: str = "fra+eng"
    tessdata: str | None = None
    model_min_free_gib: float = Field(default=5.0, ge=2.2, le=12)
    memory_stop_gib: float = Field(default=1.0, ge=1.0, le=4.0)
    generation_timeout_seconds: int = Field(default=180, ge=30, le=600)
    embedding_timeout_seconds: int = Field(default=180, ge=30, le=600)
    llm_context_tokens: int = Field(default=4096, ge=1024, le=4096)
    llm_output_tokens: int = Field(default=1000, ge=128, le=1000)
    cpu_threads: int = Field(default=4, ge=1, le=8)

    @model_validator(mode="before")
    @classmethod
    def profile_defaults(cls, data):
        if isinstance(data, dict) and data.get("profile") == "light":
            defaults = {
                "embedding_model": "intfloat/multilingual-e5-small",
                "embedding_revision": "614241f622f53c4eeff9890bdc4f31cfecc418b3",
                "embedding_cache": "models/multilingual-e5-small",
                "embedding_dimension": 384,
                "embedding_max_tokens": 256,
                "llm_model": "qwen2.5:1.5b",
                "qdrant_collection": "maintidoc_text_dev_e5_small_v1",
                "chunk_tokens": 192,
                "chunk_overlap": 32,
                "retrieval_k": 2,
                "retrieval_min_score": 0.75,
                "model_min_free_gib": 2.2,
                "llm_context_tokens": 2048,
                "llm_output_tokens": 600,
            }
            data = {**defaults, **data}
        return data

    @model_validator(mode="after")
    def validate_chunking(self):
        expected = 384 if self.profile == "light" else 1024
        if self.embedding_dimension != expected:
            raise ValueError("Dimension incompatible avec le profil sélectionné")
        if self.profile == "academic" and self.model_min_free_gib < 5:
            raise ValueError("Le profil académique conserve une garde de 5 Gio minimum")
        if self.profile == "light" and (
            self.embedding_model != "intfloat/multilingual-e5-small"
            or self.llm_model != "qwen2.5:1.5b"
            or self.embedding_batch_size != 1
            or self.qdrant_collection == "maintidoc_text_v1"
            or self.embedding_cache.resolve() == Path("models/bge-m3").resolve()
        ):
            raise ValueError("Le profil léger exige son modèle, cache et collection séparés")
        if self.profile == "academic" and self.embedding_model != "BAAI/bge-m3":
            raise ValueError("Le profil académique conserve BGE-M3")
        if self.chunk_overlap >= self.chunk_tokens:
            raise ValueError("chunk_overlap doit être inférieur à chunk_tokens")
        if self.chunk_tokens + 8 > self.embedding_max_tokens:
            raise ValueError("chunk_tokens doit laisser une marge de 8 tokens pour l'encodeur")
        return self

    @field_validator("embedding_dimension", mode="before")
    @classmethod
    def parse_embedding_dimension(cls, value: object) -> object:
        """Accepter la représentation .env sans modifier la dimension imposée."""
        return 1024 if isinstance(value, str) and value.strip() == "1024" else value

    @field_validator("require_ticket_approval", mode="before")
    @classmethod
    def parse_ticket_approval(cls, value: object) -> object:
        """Accepter true dans .env tout en refusant de désactiver l'approbation."""
        return True if isinstance(value, str) and value.strip().lower() == "true" else value
