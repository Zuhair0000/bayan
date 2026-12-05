"""Tests for bayan.text_norm."""

from bayan.text_norm import (
    detect_language,
    fix_reversed_numbers,
    light_stem,
    normalize_arabic,
    tokenize,
)


def test_normalize_removes_diacritics_and_unifies_alef():
    assert normalize_arabic("إِسْهَال") == "اسهال"


def test_normalize_converts_arabic_digits():
    assert normalize_arabic("٣٠٪") == "30٪"


def test_light_stem_keeps_two_letters():
    assert light_stem("بالسل") == "سل"
    assert light_stem("السل") == "سل"
    assert light_stem("الم") == "الم"  # only one letter would remain


def test_same_word_with_prefixes_gives_same_token():
    assert tokenize("بالسكري", "ar") == tokenize("السكري", "ar")


def test_reversed_numbers_are_fixed():
    assert fix_reversed_numbers("توفي 000 530 شخص") == "توفي 530 000 شخص"
    assert fix_reversed_numbers("500 2") == "2 500"


def test_correct_and_ambiguous_numbers_are_left_alone():
    assert fix_reversed_numbers("530 000") == "530 000"
    assert fix_reversed_numbers("123 456") == "123 456"
    assert fix_reversed_numbers("في عام 2022") == "في عام 2022"


def test_detect_language():
    assert detect_language("ما هي أعراض السكري؟") == "ar"
    assert detect_language("What are the symptoms of diabetes?") == "en"
