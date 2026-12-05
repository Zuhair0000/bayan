"""Tests for bayan.loader."""

from bayan.loader import load_corpus, parse_sections

SAMPLE = """# Malnutrition

##Key facts
- Fact one.

## Overview
Text.

### Subsection
More text.
"""


def test_title_and_sections():
    title, sections = parse_sections(SAMPLE)
    assert title == "Malnutrition"
    assert [s.heading for s in sections] == ["Key facts", "Overview", "Subsection"]
    assert [s.level for s in sections] == [2, 2, 3]
    assert [s.index for s in sections] == [0, 1, 2]


def test_heading_without_space_is_found():  # data card issue #2
    _, sections = parse_sections("# T\n##Key facts\nx")
    assert sections[0].heading == "Key facts"


def test_last_section_is_kept():
    _, sections = parse_sections(SAMPLE)
    assert sections[-1].text == "More text."


def test_corpus_has_46_sheets():
    sheets = load_corpus()
    assert len(sheets) == 46
    assert {s.lang for s in sheets} == {"en", "ar"}
