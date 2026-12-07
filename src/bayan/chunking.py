from dataclasses import dataclass
from functools import lru_cache

from transformers import AutoTokenizer

from bayan.config import get_settings
from bayan.loader import FactSheet


@dataclass
class Chunk:
    chunk_id: str
    sheet_id: str
    lang: str
    title: str
    url: str
    section_index: int
    heading: str
    part: int
    text: str

    @property
    def embed_text(self) -> str:
        return f"{self.title} › {self.heading}\n\n{self.text}"


@lru_cache
def _tokenizer():
    return AutoTokenizer.from_pretrained(get_settings().embedding_model)


def count_tokens(text: str) -> int:
    return len(_tokenizer().encode(text, add_special_tokens=False))


def pack_paragraphs(text: str, max_tokens: int, overlap_tokens: int) -> list[str]:
    paragraphs = [p for p in text.split("\n") if p.strip()]
    parts: list[list[str]] = []
    current: list[str] = []
    size = 0

    for paragraph in paragraphs:
        n = count_tokens(paragraph)
        if current and size + n > max_tokens:
            parts.append(current)
            carry: list[str] = []
            carry_size = 0
            for prev in reversed(current):
                previous_size = count_tokens(prev)
                if carry_size + previous_size > overlap_tokens:
                    break
                carry.insert(0, prev)
                carry_size += previous_size
            current, size = carry, carry_size
        current.append(paragraph)
        size += n
    if current:
        parts.append(current)
    return ["\n".join(part) for part in parts]


def make_chunks(sheets: list[FactSheet]) -> list[Chunk]:
    settings = get_settings()
    chunks = []
    for sheet in sheets:
        for section in sheet.sections:
            if not section.text:
                continue
            parts = pack_paragraphs(
                section.text, settings.chunk_max_tokens, settings.chunk_overlap_tokens
            )
            for part_no, part_text in enumerate(parts):
                chunks.append(
                    Chunk(
                        chunk_id=f"{sheet.lang}:{sheet.sheet_id}:{section.index}:{part_no}",
                        sheet_id=sheet.sheet_id,
                        lang=sheet.lang,
                        title=sheet.title,
                        url=sheet.url,
                        section_index=section.index,
                        heading=section.heading,
                        part=part_no,
                        text=part_text,
                    )
                )
    return chunks
