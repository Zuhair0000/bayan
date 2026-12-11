import argparse
import json
import logging
import subprocess
import time
from datetime import datetime
from pathlib import Path
from statistics import mean, median

from bayan.config import EVAL_DIR, RESULTS_DIR, get_settings
from bayan.log import setup_logging
from bayan.metrics import hit_at_k, ndcg_at_k, reciprocal_rank, relevances
from bayan.retrieval import MODES, retrieve

logger = logging.getLogger(__name__)
METRICS = ("hit@1", "hit@5", "mrr", "ndcg@10")


def load_questions(split: str) -> list[dict]:
    path = EVAL_DIR / "datasets" / f"{split}.jsonl"
    with path.open(encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    return [r for r in rows if r.get("gold")]


def git_hash() -> str:
    out = subprocess.run(["git", "rev_parse", "--short", "HEAD"], capture_output=True, text=True)
    return out.stdout.strip() or "unknows"


def evaluate(questions: list[dict], mode: str) -> list[dict]:
    rows = []
    for q in questions:
        gold = {(g["sheet_id"], g["section_index"]) for g in q["gold"]}
        start = time.perf_counter()
        hits = retrieve(q["question"], q["lang"], mode=mode, k=10)
        seconds = time.perf_counter() - start
        rels = relevances([(h.chunk.sheet_id, h.chunk.section_index) for h in hits], gold)
        rows.append(
            {
                "id": q["id"],
                "lang": q["lang"],
                "category": q.get("category", ""),
                "hit@1": hit_at_k(rels, 1),
                "hit@5": hit_at_k(rels, 5),
                "mrr": reciprocal_rank(rels),
                "ndcg@10": ndcg_at_k(rels, 10, len(gold)),
                "seconds": round(seconds, 3),
                "retrieved": [h.chunk.chunk_id for h in hits],
            }
        )
    return rows


def summarize(rows: list[dict]) -> dict:
    summary = {}
    for lang in sorted({r["lang"] for r in rows}):
        subset = [r for r in rows if r["lang"] == lang]
        summary[lang] = {m: round(mean(r[m] for r in subset), 3) for m in METRICS}
        summary[lang]["median_seconds"] = round(median(r["seconds"] for r in subset), 3)
        summary[lang]["n"] = len(subset)
    return summary


def save_run(mode: str, split: str, rows: list[dict], summary: dict) -> Path:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = RESULTS_DIR / f"{stamp}_{split}_{mode.replace('+', '-')}"
    run_dir.mkdir(parents=True)
    settings = get_settings().model_dump(exclude={"openai_api_key", "anthropic_api_key"})
    meta = {"mode": mode, "split": split, "git": git_hash(), "settings": settings}
    report = json.dumps({"meta": meta, "summary": summary}, indent=2)
    (run_dir / "summary.json").write_text(report, encoding="utf-8")
    with (run_dir / "per_question.jsonl").open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return run_dir


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=MODES, default="dense")
    parser.add_argument("--split", choices=("dev", "test"), default="dev")
    parser.add_argument("--final", action="store_true", help="required for the test set")
    args = parser.parse_args()
    if args.split == "test" and not args.final:
        raise SystemExit("The test set runs once, at the end. Add --final when that time comes.")

    setup_logging(get_settings().log_level)
    rows = evaluate(load_questions(args.split), args.mode)
    summary = summarize(rows)
    run_dir = save_run(args.mode, args.split, rows, summary)
    for lang, scores in summary.items():
        logger.info("%s %s: %s", args.mode, lang, scores)
    logger.info("Saved to %s", run_dir)


if __name__ == "__main__":
    main()
