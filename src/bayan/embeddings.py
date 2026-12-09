from functools import lru_cache

import numpy as np
from sentence_transformers import SentenceTransformer

from bayan.config import get_settings


@lru_cache
def get_model() -> SentenceTransformer:
    return SentenceTransformer(get_settings().embedding_model)


def embed(texts: list[str], batch_size: int = 16) -> np.ndarray:
    return get_model().encode(
        texts, batch_size=batch_size, normalize_embeddings=True, show_progress_bar=len(texts) > 50
    )
