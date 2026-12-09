import json
import logging
from dataclasses import asdict

import chromadb

from bayan.chunking import Chunk, make_chunks
from bayan.config import CHROMA_COLLECTION, CHUNKS_PATH, VECTOR_DB_DIR, get_settings
from bayan.embeddings import embed
from bayan.loader import LANGS, load_corpus
from bayan.log import setup_logging

logger = logging.getLogger(__name__)


def save_chunks(chunks: list[Chunk]) -> None:
    CHUNKS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with CHUNKS_PATH.open("w", encoding="utf-8") as f:
        for chunk in chunks:
            f.write(json.dumps(asdict(chunk), ensure_ascii=False) + "\n")


def build_index(chunks: list[Chunk]) -> None:
    client = chromadb.PersistentClient(path=str(VECTOR_DB_DIR))
    for lang in LANGS:
        name = CHROMA_COLLECTION.format(lang=lang)
        try:
            client.delete_collection(name)
        except Exception:
            pass
        collection = client.create_collection(name)

        lang_chunks = [c for c in chunks if c.lang == lang]
        vectors = embed([c.embed_text for c in lang_chunks])
        collection.add(
            ids=[c.chunk_id for c in lang_chunks],
            embeddings=vectors.tolist(),
            documents=[c.text for c in lang_chunks],
            metadatas=[
                {"sheet_id": c.sheet_id, "section_index": c.section_index} for c in lang_chunks
            ],
        )
        logger.info("%s: %d chunks, %d dimensions", name, collection.count(), vectors.shape[1])


def main() -> None:
    setup_logging(get_settings().log_level)
    sheets = load_corpus()
    chunks = make_chunks(sheets)
    save_chunks(chunks)
    build_index(chunks)
    logger.info("Ingestion complete: %d sheets, %d chunks", len(sheets), len(chunks))


if __name__ == "__main__":
    main()
