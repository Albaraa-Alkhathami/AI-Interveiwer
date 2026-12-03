"""Apply a reviewed subject-relabel file to combined_dataset.csv.

The file has three columns: `question`, `old_subject`, `new_subject`. Every row
must match exactly one dataset row whose current subject still equals
`old_subject`; anything else aborts before a single row is written, because a
half-applied relabel is worse than none.

`data_flag` is recomputed from the same rule the generators use (a subject with
fewer than 20 questions is flagged `limited data (<20 questions)`), and the pass
refuses to move rows if doing so would empty a subject x difficulty cell.

Usage:
    python relabel_subjects.py subject_relabels.csv           # dry run
    python relabel_subjects.py subject_relabels.csv --apply
"""
import argparse
import csv
import os
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent
SRC = BASE / "combined_dataset.csv"
COLS = ["prompt", "question", "answer", "subject", "difficulty", "data_flag"]
LIMITED = "limited data (<20 questions)"


def norm(text: str) -> str:
    return " ".join((text or "").split())


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("review", help="reviewed CSV: question, old_subject, new_subject")
    ap.add_argument("--apply", action="store_true", help="write the CSV (dry run otherwise)")
    args = ap.parse_args()

    rows = list(csv.DictReader(open(SRC, newline="", encoding="utf-8")))
    review = list(csv.DictReader(open(BASE / args.review, newline="", encoding="utf-8")))
    subjects = {r["subject"] for r in rows}

    by_question: dict[str, list[int]] = {}
    for i, row in enumerate(rows):
        by_question.setdefault(norm(row["question"]), []).append(i)

    moves: list[tuple[int, str, str]] = []
    problems: list[str] = []
    for entry in review:
        key = norm(entry["question"])
        hits = by_question.get(key, [])
        new = entry["new_subject"].strip()
        if len(hits) != 1:
            problems.append(f"{len(hits)} rows match: {entry['question'][:70]}")
        elif new not in subjects:
            problems.append(f"unknown subject {new!r}: {entry['question'][:60]}")
        elif rows[hits[0]]["subject"] != entry["old_subject"].strip():
            problems.append(f"subject changed since review ({rows[hits[0]]['subject']!r}): "
                            f"{entry['question'][:60]}")
        else:
            moves.append((hits[0], entry["old_subject"].strip(), new))
    if problems:
        print(f"FATAL: {len(problems)} problem(s), nothing written")
        for p in problems[:10]:
            print("  " + p)
        raise SystemExit(1)
    if len({i for i, _o, _n in moves}) != len(moves):
        raise SystemExit("FATAL: duplicate rows in the review file, nothing written")

    before = Counter(r["subject"] for r in rows)
    touched = [r for r in rows]
    for i, _old, new in moves:
        touched[i] = dict(touched[i], subject=new)
    after = Counter(r["subject"] for r in touched)

    cells_before = {(r["subject"], r["difficulty"]) for r in rows}
    cells_after = {(r["subject"], r["difficulty"]) for r in touched}
    lost = sorted(cells_before - cells_after)
    if lost:
        print(f"FATAL: {len(lost)} cell(s) would be emptied, nothing written: {lost[:5]}")
        raise SystemExit(1)

    print(f"relabels: {len(moves)}  rows: {len(rows):,}  cells: {len(cells_after)}")
    for subject in sorted({s for _i, _o, s in moves} | {o for _i, o, _n in moves}):
        if before[subject] != after[subject]:
            print(f"  {subject:32} {before[subject]:5} -> {after[subject]:5}")
    flagged = {s for s, n in after.items() if n < 20}
    print(f"subjects under 20 (flagged limited data): {len(flagged)}")

    if not args.apply:
        print("\ndry run: nothing written")
        return
    backup = BASE / "combined_dataset_before_relabel.csv"
    if not backup.exists():
        backup.write_bytes(SRC.read_bytes())
        print(f"backup written: {backup.name}")
    for r in touched:
        r["data_flag"] = LIMITED if after[r["subject"]] < 20 else ""
    tmp = SRC.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, extrasaction="ignore")
        w.writeheader()
        w.writerows(touched)
    os.replace(tmp, SRC)
    print(f"applied {len(moves)} relabels -> {SRC.name}")


if __name__ == "__main__":
    main()
