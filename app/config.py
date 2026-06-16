from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "AI Financial Analysis Assistant"
    APP_VERSION: str = "0.1.0"
    API_PREFIX: str = "/api/v1"

    DATABASE_URL: str = "postgresql+psycopg://postgres:postgres@localhost:5432/financial_ai"

    OPENAI_API_KEY: str
    OPENAI_CHAT_MODEL: str = "gpt-4o-mini"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"

    STORAGE_DIR: Path = Path("storage")
    REPORTS_DIR: Path = Path("storage/reports")
    VECTOR_DIR: Path = Path("storage/vector_store")
    FAISS_INDEX_PATH: Path = Path("storage/vector_store/faiss.index")
    FAISS_METADATA_PATH: Path = Path("storage/vector_store/metadata.json")

    CHUNK_SIZE: int = 1200
    CHUNK_OVERLAP: int = 200
    RETRIEVAL_TOP_K: int = 6
    RETRIEVAL_CANDIDATE_K: int = 30

    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()

    settings.STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    settings.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    settings.VECTOR_DIR.mkdir(parents=True, exist_ok=True)

    return settings


settings = get_settings()