import re

DIACRITICS = re.compile(r"[\u064B-\u0652\u0670]")
QURANIC_MARKS = re.compile(r"[\u06D6-\u06ED]")
TATWEEL = "\u0640"
ALEF_VARIANTS = re.compile(r"[\u0622\u0623\u0625\u0671]")
DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def normalize_arabic(text: str) -> str:
    text = DIACRITICS.sub("", text)
    text = QURANIC_MARKS.sub("", text)
    text = text.replace(TATWEEL, "")
    text = ALEF_VARIANTS.sub("ا", text)
    text = text.replace("ى", "ي").replace("ة", "ه")
    return text.translate(DIGITS)


PREFIXES = ("وال", "بال", "كال", "فال", "لل", "ال")
MIN_REMAIN = 2
TOKEN = re.compile(r"\w+")


def light_stem(token: str) -> str:
    for prefix in PREFIXES:
        if token.startswith(prefix) and len(token) - len(prefix) >= MIN_REMAIN:
            return token[len(prefix) :]
    return token


def tokenize(text: str, lang: str) -> list[str]:
    """Tokens for BM25. Index and queries MUST use this same function."""
    if lang == "ar":
        return [light_stem(t) for t in TOKEN.findall(normalize_arabic(text).lower())]
    return TOKEN.findall(text.lower())


SPACED_NUMBER = re.compile(r"(?<!\d)\d{1,3}(?: \d{1,3})+(?!\d)")


def _fix_one(match: re.Match) -> str:
    groups = match.group(0).split(" ")
    looks_reversed = len(groups[-1]) < 3 or groups[0].startswith("0")
    shape_ok = all(len(g) == 3 for g in groups[:-1])
    if looks_reversed and shape_ok:
        return " ".join(reversed(groups))
    return match.group(0)  # correct, or ambiguous: leave it alone


def fix_reversed_numbers(text: str) -> str:
    return SPACED_NUMBER.sub(_fix_one, text)


ARABIC_LETTER = re.compile(r"[\u0600-\u06FF]")
LATIN_LETTER = re.compile(r"[A-Za-z]")


def detect_language(text: str) -> str:
    arabic = len(ARABIC_LETTER.findall(text))
    latin = len(LATIN_LETTER.findall(text))
    return "ar" if arabic > latin else "en"
