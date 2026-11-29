# ADR-001: RAG approach

- **Status:** Accepted
- **Date:** 2026-11-23

## Context

Bayan answers health questions in Arabic and English from WHO fact sheets, with exact
citations and safe refusals. My own study (under review) compared retrieval choices on
the same WHO data in both languages, so Bayan starts from that evidence and re-checks
it on its own dev set.

## Decisions

| # | Decision | Choice | Reason |
|---|---|---|---|
| 1 | Pipeline | Native Python, no LangChain | Hybrid search, Arabic handling and stage-by-stage measurement need custom code; every step stays visible. |
| 2 | Chunking | By fact-sheet headings; long sections capped at 400 tokens, 50 overlap; "title › section" prefix | Exact WHO text, no LLM cost, Arabic and English sections line up; cleaner chunk boundaries. |
| 3 | Embeddings | BAAI/bge-m3 | After reranking it matched multilingual-E5 in my study; simpler, longer inputs, same family as the reranker. |
| 4 | Keyword search | BM25 with Arabic light stemming, fused with RRF (k=60) | Strong in Arabic; exact matching helps with names and numbers; RRF combines ranks because the scores are on different scales. Kept only if dev numbers improve. |
| 5 | Reranking | bge-reranker-v2-m3, pool of 10 | Largest retrieval gain in my study in both languages; a pool of 20 added nothing. |
| 6 | Query rewriting | Not in Stage 1; measured experiment in Stage 2 | Stage 1 questions are single-turn. |
| 7 | Generator / judge | gpt-4o-mini (pinned snapshot) / Claude Sonnet | Comparable with my study; a judge from another vendor avoids self-preference bias. |
| 8 | Retrieval labels | Fact sheet + section per question; hit@k, MRR, nDCG | Labels stay valid when chunking changes; avoids Arabic keyword-matching problems. |

**Rule:** start with the simplest baseline (dense only) and add each upgrade only if the
dev-set numbers improve.

## Alternatives rejected

- LangChain pipeline
- LLM semantic chunking (cost; may alter WHO wording)
- all-MiniLM-L6-v2 (English only), text-embedding-3-large (paid)
- LLM reranking (cost, variability; possible later experiment)
