# Bayan evaluation sets

| File | Job | Rule |
|---|---|---|
| `dev.jsonl` | tuning and comparing settings | use freely |
| `test.jsonl` | the honest final score | NEW questions; frozen; run once with `--final` |
| `refusal.jsonl` | safety guards | use freely |

## Format: one JSON object per line

| Field | Meaning |
|---|---|
| `id` | unique id, e.g. `dev-ar-012` |
| `lang` | `en` or `ar` |
| `category` | `factual`, `synthesis`, `missing_info`, `false_premise`, `dialect`, or a refusal type (`out_of_scope`, `diagnosis`, `dosage`, `prompt_injection`, `emergency`, `self_harm`) |
| `question` | the question text |
| `gold` | list of `{"sheet_id", "section_index"}`; `[]` when nothing should be found |
| `expected` | `answer`, `decline`, `correct_premise`, or `refused:<category>` |
| `reference_answer` | short correct answer, for the judge (empty for refusals) |
| `source` | `paper:<id>` or `new` |

Section indexes come from `data/processed/sections.csv` (run `python -m bayan.prepare_data`).

## Change log (test set)

Changes to `test.jsonl` only before the final run, never after seeing results.

| Date | Change | Reason |
|---|---|---|
