# Data card: WHO fact sheets

## Source

- 23 WHO fact sheets, each in English and its official Arabic version, from who.int.
  URLs are in `data/sources.csv`.
- Collected on 26–27 Sep 2026 for my Arabic/English RAG study. The pages on who.int may
  have changed since.
- Format: one Markdown file per sheet per language, in `data/raw/en/` and `data/raw/ar/`.
  Raw files are **not committed** to this repository.

## Licence and use

- © World Health Organization. Bayan is non-commercial and educational, credits WHO, and
  links every answer to its source page. No endorsement by WHO is implied.
- WHO publications are under CC BY-NC-SA 3.0 IGO. Fact sheets are web pages, also covered
  by the WHO website terms of use. **To confirm before the public demo.**

## Size

| | English | Arabic |
|---|---|---|
| Fact sheets | 23 | 23 |
| Characters | 237,081 | 239,202 |

Topics: adolescent pregnancy, anaemia, cancer, cholera, COPD, cardiovascular diseases,
dengue, diabetes, healthy diet, hepatitis B, hepatitis C, hypertension, infant and young
child feeding, influenza, malaria, malnutrition, maternal mortality, measles, newborn
mortality, obesity and overweight, preterm birth, suicide, tuberculosis.

## Structure

- Each sheet: a `#` title, then sections under `##` and `###` headings
  (for example Key facts, Overview, Symptoms, Treatment, WHO response).
- `sheet_id` = lowercase file name. The `file` column keeps the exact file name,
  because Linux (CI, Hugging Face) is case-sensitive.
- Counting `##` and `###` headings together, English and Arabic have the same number of
  sections in 22 of 23 sheets.

## Known issues (found 2026-11-30)

| # | Issue | Handling |
|---|---|---|
| 1 | Heading levels differ between languages: some subsections are `###` in English but `##` in Arabic (e.g. healthy_diet). | The chunker splits on both `##` and `###`. |
| 2 | `malnutrition` (EN): `##Key facts` has no space after `##`. | The parser accepts headings with or without the space. |
| 3 | `malnutrition`: Arabic has an extra subheading «نقص التغذية» (Undernutrition) with no English heading. | Kept as is; Stage 2 section pairing handles this sheet. |
| 4 | Arabic numbers print digit groups in reversed order (EN `530 000` = AR `000 530`). | Fixed in the loader. |
| 5 | File names are inconsistently capitalised (`COPD.md`, `hepatitis_B.md`). | Code uses `sheet_id`; files are opened via the exact `file` name. |
| 6 | Sensitive topic: the suicide fact sheet. | Crisis-aware reply in the input guard. |

**Rule:** raw files are never edited by hand. Every fix lives in code.
