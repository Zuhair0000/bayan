"""Retrieval metrics. Relevance is binary: does the chunk come from a gold section?"""

import math

Key = tuple[str, int]


def relevances(retrieved: list[Key], gold: set[Key]) -> list[int]:
    """1 for the FIRST chunk of each gold section, else 0.

    A section split into two chunks counts once, so nDCG can't pass 1.0.
    """
    seen: set[Key] = set()
    rels = []

    for key in retrieved:
        if key in gold and key not in seen:
            rels.append(1)
            seen.add(key)
        else:
            rels.append(0)
    return rels


def hit_at_k(rels: list[int], k: int) -> float:
    return float(any(rels[:k]))


def reciprocal_rank(rels: list[int]) -> float:
    for rank, rel in enumerate(rels, start=1):
        if rel:
            return 1.0 / rank
    return 0.0


def dcg(rels: list[int]) -> float:
    return sum(rel / math.log2(i + 2) for i, rel in enumerate(rels))


def ndcg_at_k(rels: list[int], k: int, n_gold: int) -> float:
    """The ideal list has ALL gold sections at the top, found or not."""
    ideal = dcg([1] * min(n_gold, k))
    return dcg(rels[:k]) / ideal if ideal else 0.0
