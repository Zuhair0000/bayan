import csv
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path

from bayan.config import DATA_DIR
from bayan.text_norm import fix_reversed_numbers

logger = logging.getLogger(__name__)

HEADING = re.compile(r"^(#{1,3})\s*(.+?)\s*$")
LANGS = ("en", "ar")


@dataclass
class Section:
    index: int
    heading: str
    level: int
    text: str


@dataclass
class FactSheet:
    sheet_id: str
    lang: str
    title: str
    url: str
    sections: list[Section] = field(default_factory=list)


def parse_sections(markdown: str) -> tuple[str, list[Section]]:
    """Split the fact sheet into its title and sections"""
    title = ""
    sections: list[Section] = []
    heading: str | None = None
    level = 0
    lines: list[str] = []

    def close_section() -> None:
        body = "\n".join(lines).strip()
        if heading is None:
            if body:
                logger.warning.warn("Text before the first heading was ignored: %.60s", body)
            return
        sections.append(Section(len(sections), heading, level, body))

    for line in markdown.splitlines():
        match = HEADING.match(line)
        if not match:
            lines.append(line)
            continue
        depth, text = len(match.group(1)), match.group(2)
        if depth == 1:
            title = text
            continue
        close_section()
        heading, level, lines = text, depth, []

    close_section()
    return title, sections


def load_sheet(path: Path, sheet_id: str, lang: str, url: str) -> FactSheet:
    text = path.read_text(encoding="utf-8")

    if lang == "ar":
        text = fix_reversed_numbers(text)
    title, sections = parse_sections(text)

    if not sections:
        raise ValueError(f"No sections found in {path}")
    return FactSheet(sheet_id, lang, title, url, sections)


def load_corpus(
    raw_dir: Path = DATA_DIR / "raw", sources_csv: Path = DATA_DIR / "sources.csv"
) -> list[FactSheet]:
    """Load every sheet listed in sources.csv, in both languages"""
    with sources_csv.open(encoding="utf-8") as f:
        sources = list(csv.DictReader(f))

    sheets = []
    for row in sources:
        for lang in LANGS:
            path = raw_dir / lang / row["file"]
            if not path.exists():
                raise FileNotFoundError(path)
            sheets.append(load_sheet(path, row["sheet_id"], lang, row[f"url_{lang}"]))

    logger.info("Loaded %d fact sheets from %d sources", len(sheets), len(sources))
    return sheets
