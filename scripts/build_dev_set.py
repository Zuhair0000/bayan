"""Build the dev set from the paper's 112 questions per language.

The paper's gold labels point to its fixed 400-token chunks. Bayan's gold
labels are (sheet_id, section_index). This script maps one to the other.
Unclear cases are flagged for a manual check, never guessed.

Usage:
    uv run python scripts/build_dev_set.py "/path/to/RAG research/research"
"""

import json
import logging
import sys
from pathlib import Path

from bayan.config import DATA_DIR, EVAL_DIR
from bayan.log import setup_logging
from bayan.text_norm import fix_reversed_numbers, normalize_arabic

logger = logging.getLogger(__name__)

SHINGLE = 8  # this many words in a row must match for a chunk to "touch" a section
NOT_ANSWERABLE = "Not answerable"
FALSE_PREMISE = "This question rests on a false premise"
OVERRIDES = EVAL_DIR / "datasets" / "dev_overrides.json"
REVIEW = EVAL_DIR / "datasets" / "dev_review.md"
DIALECT = EVAL_DIR / "datasets" / "dev_dialect.txt"


def read_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def norm(text: str, lang: str) -> str:
    """Make paper text and Bayan text comparable: same numbers, letters, spaces."""
    text = fix_reversed_numbers(text)
    if lang == "ar":
        text = normalize_arabic(text)
    return " ".join(text.lower().split())


def shingles(text: str) -> set[str]:
    words = text.split()
    return {" ".join(words[i : i + SHINGLE]) for i in range(len(words) - SHINGLE + 1)}


def classify(q: dict) -> tuple[str, str]:
    """Return (expected, category) for an English paper question."""
    if q["question_type"] != "unanswerable":
        return "answer", q["question_type"]
    if q["gold_answer"].startswith(FALSE_PREMISE):
        return "correct_premise", "false_premise"
    if q["gold_answer"].startswith(NOT_ANSWERABLE):
        return "decline", "missing_info"
    raise ValueError(f"{q['id']}: unknown kind of unanswerable question")


def map_passage(passage, keywords, lang, chunks, sections):
    """Map one paper chunk to Bayan section(s). Returns (labels, problem)."""
    sheet_id = passage["doc_id"].lower()
    chunk = shingles(norm(chunks[(passage["doc_id"], passage["chunk_id"])], lang))
    touched = [s for s in sections[(sheet_id, lang)] if shingles(norm(s["text"], lang)) & chunk]
    if not touched:
        return [], f"{sheet_id}: chunk touches no section"

    kws = [norm(k, lang) for k in keywords]
    scores = {s["index"]: sum(k in norm(s["text"], lang) for k in kws) for s in touched}
    best = max(scores.values())
    if best == 0:
        return [], f"{sheet_id}: no keyword found in touched sections"

    labels = [{"sheet_id": sheet_id, "section_index": i} for i, sc in scores.items() if sc == best]
    problem = f"{sheet_id}: tie between {len(labels)} sections" if len(labels) > 1 else None
    return labels, problem


def build_row(q, lang, expected, category, chunks, sections):
    gold, problems = [], []
    if expected == "answer":
        for passage in q["gold_passages"]:
            labels, problem = map_passage(passage, q["keywords"], lang, chunks, sections)
            gold += [g for g in labels if g not in gold]
            if problem:
                problems.append(problem)
    elif expected == "correct_premise":
        problems.append("false premise: label the correcting section by hand")

    row = {
        "id": f"dev_{lang}_{q['id']}",
        "lang": lang,
        "category": category,
        "question": q["question"],
        "gold": gold,
        "expected": expected,
        "reference_answer": q["gold_answer"],
        "source": f"paper:{q['id']}",
    }
    return row, problems


def to_arabic(g: dict) -> list[dict]:
    """EN label -> AR label(s). Arabic malnutrition has one extra subheading at index 3."""
    if g["sheet_id"] != "malnutrition":
        return [g]
    i = g["section_index"]
    if i == 2:
        indexes = [2, 3]  # Arabic splits EN section 2 into two sections
    elif i > 2:
        indexes = [i + 1]
    else:
        indexes = [i]
    return [{"sheet_id": "malnutrition", "section_index": j} for j in indexes]


def arabic_row(q, en_row, en_problems):
    """Arabic sections line up with English ones by index, so reuse the English gold."""
    row = {
        **en_row,
        "id": f"dev_ar_{q['id']}",
        "lang": "ar",
        "question": q["question"],
        "reference_answer": q["gold_answer"],
    }
    problems = list(en_problems)
    row["gold"] = [a for g in en_row["gold"] for a in to_arabic(g)]
    return row, problems


def load_overrides() -> dict:
    """Hand-checked gold labels. They win over the automatic mapping."""
    if not OVERRIDES.exists():
        return {}
    return json.loads(OVERRIDES.read_text(encoding="utf-8"))


def write_review(items, sections) -> None:
    """A Markdown sheet to read while filling dev_overrides.json."""
    lines = ["# Dev set: manual check", ""]
    for q, row, problems in items:
        auto = {(g["sheet_id"], g["section_index"]) for g in row["gold"]}
        lines += [
            f"## {q['id']} · {row['category']}",
            "",
            f"**Q:** {q['question']}",
            "",
            f"**Answer:** {q['gold_answer']}",
            "",
            f"**Why flagged:** {'; '.join(problems)}",
            "",
        ]
        for doc in q["source_docs"]:
            sheet_id = doc.lower()
            lines.append(f"### {sheet_id}")
            for s in sections[(sheet_id, "en")]:
                mark = "⭐ " if (sheet_id, s["index"]) in auto else ""
                preview = " ".join(s["text"].split())[:150]
                lines.append(f"- {mark}[{s['index']}] **{s['heading']}**: {preview}")
            lines.append("")

    lines += ["## Malnutrition: EN vs AR index", ""]
    en, ar = sections[("malnutrition", "en")], sections[("malnutrition", "ar")]
    for i in range(max(len(en), len(ar))):
        e = en[i]["heading"] if i < len(en) else "—"
        a = ar[i]["heading"] if i < len(ar) else "—"
        lines.append(f"- [{i}] {e} | {a}")
    REVIEW.write_text("\n".join(lines) + "\n", encoding="utf-8")


def dialect_rows(ar_rows: dict) -> list[dict]:
    """Dialect rewrites of MSA questions: same gold and answer, only the wording changes."""
    rows = []
    for line in DIALECT.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        paper_id, dialect, question = (part.strip() for part in line.split("|", 2))
        msa = ar_rows[paper_id]
        rows.append(
            {
                **msa,
                "id": f"dev_dialect_{paper_id}",
                "category": "dialect",
                "question": question,
                "source": "new",
                "dialect": dialect,
                "pair": msa["id"],
            }
        )
    return rows


def main() -> None:
    setup_logging()
    research = Path(sys.argv[1])

    sections = {}
    for sheet in read_jsonl(DATA_DIR / "processed" / "sheets.jsonl"):
        sections[(sheet["sheet_id"], sheet["lang"])] = sheet["sections"]

    overrides = load_overrides()
    en_rows = {}
    ar_rows = {}
    review_items = []
    rows, flagged = [], []
    for lang in ("en", "ar"):
        questions = read_jsonl(research / "qa" / f"{lang}_gold_final_112.jsonl")
        if lang == "en":
            raw_chunks = read_jsonl(research / "chunks" / "en" / "400_50.jsonl")
            chunks = {(c["doc_id"], c["chunk_id"]): c["text"] for c in raw_chunks}
        for q in questions:
            if lang == "en":
                expected, category = classify(q)
                row, problems = build_row(q, "en", expected, category, chunks, sections)
                if q["id"] in overrides:
                    row["gold"], problems = overrides[q["id"]], []
                en_rows[q["id"]] = (row, problems)
                if problems:
                    review_items.append((q, row, problems))
            else:
                row, problems = arabic_row(q, *en_rows[q["id"]])
                if f"ar:{q['id']}" in overrides:
                    row["gold"], problems = overrides[f"ar:{q['id']}"], []
                ar_rows[q["id"]] = row  # NEW: keep MSA rows so dialect rows can copy them
            rows.append(row)
            flagged += [f"{row['id']}: {p}" for p in problems]

    rows += dialect_rows(ar_rows)  # NEW: add your 10 dialect questions

    out = EVAL_DIR / "datasets" / "dev.jsonl"
    with open(out, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    logger.info("Wrote %d questions to %s", len(rows), out)
    logger.info("%d need a manual check:", len(flagged))
    for line in flagged:
        logger.info("  %s", line)
    write_review(review_items, sections)
    logger.info("Review sheet: %s", REVIEW)


if __name__ == "__main__":
    main()
