import math

from rank_bm25 import BM25Okapi

docs = [
    "bcg vaccine protects babies from severe tb".split(),
    "measles vaccine needs two doses".split(),
    "tb is treated with antibiotics".split(),
    "dengue spreads through mosquito bites".split(),
    "cholera spreads through dirty water".split(),
]
query = "bcg vaccine".split()


def bm25_scores(query, docs, k1=1.5, b=0.75):
    N = len(docs)
    avgdl = sum(len(d) for d in docs) / N
    scores = []
    for d in docs:
        L = len(d) / avgdl
        score = 0.0
        for word in query:
            n = sum(1 for doc in docs if word in doc)
            idf = math.log((N - n + 0.5) / (n + 0.5))
            tf = d.count(word)
            tf_part = tf * (k1 + 1) / (tf + k1 * (1 - b + b * L))
            score += idf * tf_part
        scores.append(score)

    return scores


mine = bm25_scores(query, docs)
library = BM25Okapi(docs).get_scores(query)
for i, (m, lib) in enumerate(zip(mine, library, strict=True)):
    print(f"doc {i}: mine={m:.4f} rank_bm25={lib:.4f}")
