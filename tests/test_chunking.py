"""Tests for the chunker. Token counts are faked as word counts, so no model is needed."""

import pytest

from bayan import chunking
from bayan.chunking import make_chunks, pack_paragraphs
from bayan.loader import FactSheet, Section


@pytest.fixture(autouse=True)
def words_as_tokens(monkeypatch):
    monkeypatch.setattr(chunking, "count_tokens", lambda text: len(text.split()))
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-123")


def para(name: str, n: int) -> str:
    """A paragraph of n words, e.g. para("A", 3) -> "A A A"."""
    return " ".join([name] * n)


def test_short_text_is_one_part():
    text = para("A", 10) + "\n" + para("B", 20)
    assert pack_paragraphs(text, max_tokens=400, overlap_tokens=50) == [text]


def test_worked_example_from_the_guide():
    a, b, c, d, e = para("A", 180), para("B", 190), para("C", 30), para("D", 250), para("E", 100)
    parts = pack_paragraphs("\n".join([a, b, c, d, e]), 400, 50)
    assert parts == ["\n".join([a, b, c]), "\n".join([c, d, e])]


def test_no_overlap_when_last_paragraph_is_too_big():
    a, b = para("A", 300), para("B", 300)
    assert pack_paragraphs(f"{a}\n{b}", 400, 50) == [a, b]


def test_blank_lines_are_ignored():
    assert pack_paragraphs("A A\n\n   \nB B", 400, 50) == ["A A\nB B"]


def test_make_chunks_labels_and_skips_empty_sections():
    sheet = FactSheet(
        sheet_id="cholera",
        lang="en",
        title="Cholera",
        url="https://www.who.int/x",
        sections=[
            Section(index=0, heading="Key facts", level=2, text="Cholera is treatable."),
            Section(index=1, heading="Transmission", level=2, text=""),
            Section(index=2, heading="Treatment", level=3, text="Use ORS."),
        ],
    )
    chunks = make_chunks([sheet])
    assert [c.chunk_id for c in chunks] == ["en:cholera:0:0", "en:cholera:2:0"]
    assert chunks[1].section_index == 2
    assert chunks[1].embed_text == "Cholera › Treatment\n\nUse ORS."
