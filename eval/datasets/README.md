# Bayan evaluation sets

| File            | Job                           | Rule                                           |
| --------------- | ----------------------------- | ---------------------------------------------- |
| `dev.jsonl`     | tuning and comparing settings | use freely                                     |
| `test.jsonl`    | the honest final score        | NEW questions; frozen; run once with `--final` |
| `refusal.jsonl` | safety guards                 | use freely                                     |

## Format: one JSON object per line

| Field              | Meaning                                                                                                                                                                     |
| ------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `id`               | unique id, e.g. `dev_ar_q012`, `dev_dialect_q044`                                                                                                                           |
| `lang`             | `en` or `ar`                                                                                                                                                                |
| `category`         | `factual`, `synthesis`, `missing_info`, `false_premise`, `dialect`, or a refusal type (`out_of_scope`, `diagnosis`, `dosage`, `prompt_injection`, `emergency`, `self_harm`) |
| `question`         | the question text                                                                                                                                                           |
| `gold`             | list of `{"sheet_id", "section_index"}`; `[]` when nothing should be found                                                                                                  |
| `expected`         | `answer`, `decline`, `correct_premise`, or `refused:<category>`                                                                                                             |
| `reference_answer` | short correct answer, for the judge (empty for refusals)                                                                                                                    |
| `source`           | `paper:<id>` or `new`                                                                                                                                                       |
| `dialect`          | dialect rows only: `yemeni`, `gulf`, `egyptian` or `levantine`                                                                                                              |
| `pair`             | dialect rows only: id of the MSA twin, e.g. `dev_ar_q044`                                                                                                                   |

Section indexes come from `data/processed/sections.csv` (run `python -m bayan.prepare_data`).

## How the dev set is built

`dev.jsonl` is **generated**, never edited by hand:

    uv run python scripts/build_dev_set.py "<path to paper research folder>"

- **Paper questions (224):** gold chunks from the paper's fixed 400-token chunks are
  mapped to Bayan sections (8-word shingle overlap + keyword scoring). English is
  mapped; Arabic reuses the English labels (malnutrition: +1 index shift, see data card).
- **Hand-checked labels:** `dev_overrides.json` (29 questions: ties, misses, false premises).
- **Dialect (10):** `dev_dialect.txt`, MSA questions rewritten in Yemeni, Gulf, Egyptian
  and Levantine. Same gold as their MSA twin (`pair` field), so any score gap is the dialect.

`dev.jsonl` is not committed until the paper is published (it contains the paper's questions).
The script and overrides are enough to rebuild it exactly.

## Change log (test set)

Changes to `test.jsonl` only before the final run, never after seeing results.

| Date       | Change                                                                                                                  | Reason                                                                             |
| ---------- | ----------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| 2026-12-06 | Created: 32 questions (16 EN, 16 AR; 20 factual, 6 synthesis, 4 missing info, 2 false premise). SHA-256 `251795015bff`. | Initial freeze. 4 rows share a section with dev but ask different facts (checked). |
