"""Validate the loaded corpus and save it for inspection and labelling.

uv run python -m bayan.prepare_data
"""

import csv
import json
import logging
from dataclasses import asdict

from bayan.config import DATA_DIR, get_settings
from bayan.loader import FactSheet, load_corpus
from bayan.log import setup_logging
from bayan.text_norm import SPACED_NUMBER

logger = logging.getLogger(__name__)
PROCESSED = DATA_DIR / "processed"
KNOWN_MISMATCH = {"malnutrition"}  # data card issue #3


def validate(sheets: list[FactSheet]) -> list[str]:
    """Return a list of problems; an empty list means the data is clean."""
    problems = []
    by_key = {(s.sheet_id, s.lang): s for s in sheets}
    for sheet_id in sorted({s.sheet_id for s in sheets}):
        en, ar = by_key.get((sheet_id, "en")), by_key.get((sheet_id, "ar"))
        if en is None or ar is None:
            problems.append(f"{sheet_id}: missing a language")
            continue
        for s in (en, ar):
            if not s.title:
                problems.append(f"{sheet_id}/{s.lang}: no title")
            if not s.url.startswith("https://www.who.int/"):
                problems.append(f"{sheet_id}/{s.lang}: bad URL {s.url}")
        if len(en.sections) != len(ar.sections) and sheet_id not in KNOWN_MISMATCH:
            problems.append(f"{sheet_id}: {len(en.sections)} EN vs {len(ar.sections)} AR sections")
        for section in ar.sections:
            leftovers = [n for n in SPACED_NUMBER.findall(section.text) if n.startswith("0")]
            if leftovers:
                problems.append(f"{sheet_id}/ar section {section.index}: reversed {leftovers}")
    return problems


def save(sheets: list[FactSheet]) -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    with (PROCESSED / "sheets.jsonl").open("w", encoding="utf-8") as f:
        for sheet in sheets:
            f.write(json.dumps(asdict(sheet), ensure_ascii=False) + "\n")
    with (PROCESSED / "sections.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["sheet_id", "lang", "index", "level", "heading", "chars"])
        for sheet in sheets:
            for s in sheet.sections:
                writer.writerow(
                    [sheet.sheet_id, sheet.lang, s.index, s.level, s.heading, len(s.text)]
                )


def main() -> None:
    setup_logging(get_settings().log_level)
    sheets = load_corpus()
    problems = validate(sheets)
    for problem in problems:
        logger.warning(problem)
    n_sections = sum(len(s.sections) for s in sheets)
    n_empty = sum(1 for s in sheets for sec in s.sections if not sec.text)
    logger.info(
        "%d sheets, %d sections (%d heading-only), %d problems",
        len(sheets),
        n_sections,
        n_empty,
        len(problems),
    )
    save(sheets)
    logger.info("Saved %s and %s", PROCESSED / "sheets.jsonl", PROCESSED / "sections.csv")


if __name__ == "__main__":
    main()
