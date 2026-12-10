import math

from bayan.metrics import hit_at_k, ndcg_at_k, reciprocal_rank, relevances


def test_relevance_counts_each_gold_section_once():
    retrieved = [("dengue", 3), ("dengue", 3), ("malaria", 1)]
    assert relevances(retrieved, {("dengue", 3)}) == [1, 0, 0]


def test_reciprocal_rank():
    assert reciprocal_rank([0, 1, 0]) == 0.5
    assert reciprocal_rank([0, 0, 0]) == 0.0


def test_hit_at_k():
    assert hit_at_k([0, 0, 1], 2) == 0.0
    assert hit_at_k([0, 0, 1], 3) == 1.0


def test_ndcg_penalises_missing_gold():
    # 2 gold sections, only one found, at rank 1 -> 0.61 (your first hand example)
    expected = 1.0 / (1.0 + 1.0 / math.log2(3))
    assert math.isclose(ndcg_at_k([1, 0, 0], 10, n_gold=2), expected)


def test_ndcg_perfect_is_one():
    # 2 gold sections at ranks 1 and 2 -> 1.0 (your second hand example)
    assert math.isclose(ndcg_at_k([1, 1, 0, 0, 0], 5, n_gold=2), 1.0)


def test_mrr_of_the_hand_example():
    rr = [reciprocal_rank(r) for r in ([1, 0, 0, 0, 0], [0, 0, 1, 0, 0], [0] * 5)]
    assert math.isclose(sum(rr) / 3, 4 / 9)  # (1 + 1/3 + 0) / 3 = 0.444
