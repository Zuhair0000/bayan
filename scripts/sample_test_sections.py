"""Pick random sections for writing the held-out test set.

Only sections that no dev question uses, with real content, one per sheet.
Writes eval/datasets/test_sampling.md to read while writing questions.

Usage:
    uv run python scripts/sample_test_sections.py
"""

import json
import logging
import random

from bayan.config import DATA_DIR, EVAL_DIR
from bayan.log import setup_logging

logger = logging.getLogger(__name__)

PER_LANG = 10  # 9 factual + 1 false premise per language
MIN_CHARS = 300  # skip heading-only and very short sections
SEED = 42
OUT = EVAL_DIR / "datasets" / "test_sampling.md"


def read_jsonl(path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def main() -> None:
    setup_logging()
    dev = read_jsonl(EVAL_DIR / "datasets" / "dev.jsonl")
    used = {(r["lang"], g["sheet_id"], g["section_index"]) for r in dev for g in r["gold"]}
    sheets = read_jsonl(DATA_DIR / "processed" / "sheets.jsonl")
    rng = random.Random(SEED)

    lines = ["# Test set: sampled sections", ""]
    for lang in ("en", "ar"):
        candidates = {}
        for sheet in sheets:
            if sheet["lang"] != lang:
                continue
            free = [
                s
                for s in sheet["sections"]
                if (lang, sheet["sheet_id"], s["index"]) not in used and len(s["text"]) >= MIN_CHARS
            ]
            if free:
                candidates[sheet["sheet_id"]] = free

        picked = rng.sample(sorted(candidates), PER_LANG)  # 10 different sheets
        lines += [f"## {lang.upper()}", ""]
        for n, sheet_id in enumerate(picked, 1):
            s = rng.choice(candidates[sheet_id])
            lines += [f"### {lang}-{n:02d} · {sheet_id} [{s['index']}] {s['heading']}", ""]
            lines += [s["text"], ""]

    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    logger.info("Sampled %d sections per language -> %s", PER_LANG, OUT)


if __name__ == "__main__":
    main()
