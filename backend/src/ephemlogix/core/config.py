"""Configuration settings for EphemLogixAI."""

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "EphemLogixAI"
    VERSION: str = "1.0.0"
    ENVIRONMENT: Literal["development", "production", "test"] = "development"
    HOST: str = "127.0.0.1"
    PORT: int = 8000

    # Privacy & Memory Constraints (Hardware bounded for 8GB i3)
    MAX_DOCUMENTS_IN_MEMORY: int = 20
    MAX_FILE_SIZE_MB: int = 25
    MAX_CHUNK_SIZE_CHARS: int = 600
    CHUNK_OVERLAP_CHARS: int = 80
    ENABLE_PREFLIGHT_PII_REDACTION: bool = True
    ENFORCE_ZERO_DISK_PERSISTENCE: bool = True
    AIRGAP_MODE: bool = (
        True  # When True, strictly blocks all external network calls; 100% offline in RAM
    )

    # AI Model & Stateless Inference
    DEFAULT_PROVIDER: Literal["gemini", "openai", "offline_mock"] = "gemini"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"

    # Embedding Dimension (Fast subword hash = 256; Gemini = 768)
    EMBEDDING_DIMENSION: int = 256


settings = Settings()
