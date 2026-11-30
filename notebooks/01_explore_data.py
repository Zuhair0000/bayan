"""Explore the WHO fact sheets: sections, sizes and spaced numbers, EN vs AR."""

import csv
import re
from pathlib import Path

RAW = Path("data/raw")
rows = list(csv.DictReader(open("data/sources.csv", encoding="utf-8")))

# Numbers written with spaces between digit groups, e.g. "610 000" or "000 610"
SPACED_NUMBER = re.compile(r"\d{1,3}(?: \d{3})+")


def headings(text):
    return [line for line in text.splitlines() if line.startswith(("## ", "### "))]


def read(lang, file):
    return (RAW / lang / file).read_text(encoding="utf-8")


header = ["sheet_id", "EN sec", "AR sec", "EN chars", "AR chars", "EN num", "AR num"]
print(f"{header[0]:32} " + " ".join(f"{h:>8}" for h in header[1:]))

mismatch = []
totals = {"en": 0, "ar": 0}
for r in rows:
    en, ar = read("en", r["file"]), read("ar", r["file"])
    totals["en"] += len(en)
    totals["ar"] += len(ar)
    if len(headings(en)) != len(headings(ar)):
        mismatch.append(r["sheet_id"])
    values = [
        len(headings(en)),
        len(headings(ar)),
        len(en),
        len(ar),
        len(SPACED_NUMBER.findall(en)),
        len(SPACED_NUMBER.findall(ar)),
    ]
    print(f"{r['sheet_id']:32} " + " ".join(f"{v:>8}" for v in values))

print("\nTotal characters:", totals)
print("Sheets where EN and AR section counts differ:", mismatch or "none")
print("\nSpaced numbers, AR diabetes:", SPACED_NUMBER.findall(read("ar", "diabetes.md")))
print("Spaced numbers, EN diabetes:", SPACED_NUMBER.findall(read("en", "diabetes.md")))
