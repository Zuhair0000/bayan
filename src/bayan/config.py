from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = ROOT / "data"
EVAL_DIR = ROOT / "eval"
RESULTS_DIR = ROOT / "results"
VECTOR_DB_DIR = ROOT / "vector_db"
CHUNKS_PATH = DATA_DIR / "processed" / "chunks.jsonl"
CHROMA_COLLECTION = "chunks_{lang}"


class Settings(BaseSettings):
    """Settings read from environment variables or the .env file."""

    model_config = SettingsConfigDict(
        env_file=ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: SecretStr
    anthropic_api_key: SecretStr | None = None

    generation_model: str = "gpt-4o-mini-2024-07-18"
    embedding_model: str = "BAAI/bge-m3"
    chunk_max_tokens: int = 400
    chunk_overlap_tokens: int = 50
    reranker_model: str = "BAAI/bge-reranker-v2-m3"
    candidate_pool: int = 10
    retrieval_k: int = 10

    seed: int = 42
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    """Create Settings once, then reuse the same object everywhere."""
    return Settings()
