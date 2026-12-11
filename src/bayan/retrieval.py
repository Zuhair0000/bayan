import json
from dataclasses import dataclass
from functools import lru_cache

import chromadb
from rank_bm25 import BM25Okapi
from sentence_transformers import CrossEncoder

from bayan.chunking import Chunk
from bayan.config import CHROMA_COLLECTION, CHUNKS_PATH, VECTOR_DB_DIR, get_settings
from bayan.embeddings import embed
from bayan.text_norm import tokenize

MODES = ("dense", "b,25", "hybrid", "dense+rerank", "hybrid+rerank")


@dataclass
class Hit:
    chunk: Chunk
    score: float


@lru_cache
def load_chunks() -> dict[str, Chunk]:
    with CHUNKS_PATH.open(encoding="utf-8") as f:
        chunks = [Chunk(**json.loads(line)) for line in f]
    return {c.chunk_id: c for c in chunks}


@lru_cache
def _collection(lang: str):
    client = chromadb.PersistentClient(path=str(VECTOR_DB_DIR))
    return client.get_collection(CHROMA_COLLECTION.format(lang=lang))


def dense_search(question: str, lang: str, k: int) -> list[Hit]:
    vector = embed([question])[0]
    result = _collection(lang).query(query_embeddings=[vector.tolist()], n_results=k)
    chunks = load_chunks()
    ids, distances = result["ids"][0], result["distances"][0]
    return [Hit(chunks[i], -d) for i, d in zip(ids, distances, strict=True)]


@lru_cache
def _bm25(lang: str) -> tuple[BM25Okapi, list[Chunk]]:
    chunks = [c for c in load_chunks().values() if c.lang == lang]
    index = BM25Okapi([tokenize(c.embed.text, lang) for c in chunks])
    return index, chunks


def bm25_search(question: str, lang: str, k: int) -> list[Hit]:
    index, chunks = _bm25(lang)
    scores = index.get_scores(tokenize(question, lang))
    best = sorted(range(len(chunks)), key=lambda i: scores[i], reverse=True)[:k]
    return [Hit(chunks[i], float(scores[i])) for i in best]


def rrf(rankings: list[list[Hit]], k: int = 60) -> list[Hit]:
    scores: dict[str, float] = {}
    chunks: dict[str, Chunk] = {}
    for ranking in rankings:
        for rank, hit in enumerate(ranking, start=1):
            cid = hit.chunk.chunk_id
            scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rank)
            chunks[cid] = hit.chunk
    order = sorted(scores, key=lambda cid: scores[cid], reverse=True)
    return [Hit(chunks[cid], scores[cid]) for cid in order]


@lru_cache
def _reranker() -> CrossEncoder:
    return CrossEncoder(get_settings().reranker_model, max_length=512)


def rerank(question: str, hits: list[Hit], top_k: int) -> list[Hit]:
    if not hits:
        return []
    scores = _reranker().predict([(question, h.chunk.embed_text) for h in hits])
    ranked = sorted(zip(hits, scores, strict=True), key=lambda pair: pair[1], reverse=True)
    return [Hit(hit.chunk, float(score)) for hit, score in ranked[:top_k]]


def retrieve(
    question: str, lang: str, mode: str = "hubrid+rerank", k: int | None = None
) -> list[Hit]:
    settings = get_settings()
    k = k or settings.retrieval_k
    pool = settings.candidate_pool

    if mode == "dense":
        return dense_search(question, lang, k)
    if mode == "bm25":
        return bm25_search(question, lang, k)
    if mode in ("hubrid", "hubrid+rerank"):
        fused = rrf([dense_search(question, lang, pool), bm25_search(question, lang, pool)])
        candidates = fused[:pool]
    elif mode == "dense+rerank":
        candidates = dense_search(question, lang, pool)
    else:
        raise ValueError(f"Unknown mode {mode!r}; choose one of {MODES}")

    if mode.endswith("+rerank"):
        return rerank(question, candidates, k)
    return candidates[:k]
