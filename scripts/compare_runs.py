"""Compare two retrieval runs question by question."""

import json
import sys
from collections import defaultdict
from pathlib import Path


def load_run(folder: str) -> dict[str, dict]:
    path = Path(folder) / "per_question.jsonl"
    with path.open(encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    return {row["id"]: row for row in rows}


def main() -> None:
    a_dir, b_dir = sys.argv[1], sys.argv[2]
    a, b = load_run(a_dir), load_run(b_dir)
    a_name = Path(a_dir).name.split("_")[-1]
    b_name = Path(b_dir).name.split("_")[-1]

    groups = defaultdict(list)
    for qid, row in a.items():
        groups[(row["lang"], row["category"])].append((row["mrr"], b[qid]["mrr"]))

    print(f"{'lang':<4} {'category':<14} {'n':>3} {a_name:>8} {b_name:>8} {'diff':>7}")
    for (lang, cat), pairs in sorted(groups.items()):
        ma = sum(p[0] for p in pairs) / len(pairs)
        mb = sum(p[1] for p in pairs) / len(pairs)
        print(f"{lang:<4} {cat:<14} {len(pairs):>3} {ma:>8.3f} {mb:>8.3f} {mb - ma:>+7.3f}")

    a_wins = [q for q in a if a[q]["mrr"] > b[q]["mrr"]]
    b_wins = [q for q in a if b[q]["mrr"] > a[q]["mrr"]]
    same = len(a) - len(a_wins) - len(b_wins)
    print(f"\n{a_name} better: {len(a_wins)} | {b_name} better: {len(b_wins)} | same: {same}")

    both_miss = [q for q in a if a[q]["hit@5"] == 0 and b[q]["hit@5"] == 0]
    print(f"Both miss the top 5: {len(both_miss)} {both_miss}")

    print("\nBig swings (rank 1 in one, outside the top 5 in the other):")
    for q in sorted(a):
        if a[q]["hit@1"] == 1 and b[q]["hit@5"] == 0:
            print(f"  {q}: {a_name} wins")
        elif b[q]["hit@1"] == 1 and a[q]["hit@5"] == 0:
            print(f"  {q}: {b_name} wins")


if __name__ == "__main__":
    main()
