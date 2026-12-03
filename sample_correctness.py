"""Draw a reproducible stratified sample of rows for the correctness review.

Strata are `subject x difficulty`; one row is taken per stratum as the strata are
visited in a seeded random order, so the draw depends only on the CSV, the seed
and N. Read-only: prints the sample and optionally writes it to CSV for grading.

Usage:
    python sample_correctness.py --n 40
    python sample_correctness.py --n 40 --seed 20261201 --out correctness_pilot.csv
    python sample_correctness.py --n 200 --seed 7 --exclude correctness_pilot.csv
"""
import argparse
import csv
import random
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent
CSV = BASE / "combined_dataset.csv"


def norm(text: str) -> str:
    return " ".join((text or "").split()).lower()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--n", type=int, default=40, help="sample size")
    ap.add_argument("--seed", type=int, default=20261201, help="draw seed")
    ap.add_argument("--out", help="write the sample here as CSV")
    ap.add_argument("--exclude", action="append", default=[],
                    help="CSV whose questions must not be drawn again")
    ap.add_argument("--show", type=int, default=0, help="print this many rows with answers")
    args = ap.parse_args()

    rows = list(csv.DictReader(open(CSV, newline="", encoding="utf-8")))
    skip: set[str] = set()
    for path in args.exclude:
        for r in csv.DictReader(open(BASE / path, newline="", encoding="utf-8")):
            skip.add(norm(r["question"]))
    rows = [r for r in rows if norm(r["question"]) not in skip]

    strata: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for row in rows:
        strata[(row["subject"], row["difficulty"])].append(row)

    # There are 138 strata, so N > 138 needs a second pass: shuffle within each
    # stratum, then take one row per stratum per round, in a seeded stratum order.
    rng = random.Random(args.seed)
    keys = sorted(strata)
    rng.shuffle(keys)
    queues = {key: strata[key][:] for key in keys}
    for key in keys:
        rng.shuffle(queues[key])
    sample: list[dict] = []
    round_no = 0
    while len(sample) < args.n:
        added = 0
        for key in keys:
            pool = queues[key]
            if round_no < len(pool) and len(sample) < args.n:
                sample.append(pool[round_no])
                added += 1
        if not added:
            raise SystemExit(f"FATAL: population exhausted at {len(sample)} rows")
        round_no += 1

    subjects = Counter(r["subject"] for r in sample)
    levels = Counter(r["difficulty"] for r in sample)
    print(f"sample: {len(sample)} of {len(rows):,} rows  seed={args.seed}")
    print(f"difficulty: {dict(levels)}")
    print(f"subjects: {len(subjects)} distinct; largest repeat {max(subjects.values())}")
    print(f"strata available: {len(strata)}")

    if args.out:
        with open(BASE / args.out, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["row", "question", "subject", "difficulty", "answer"])
            w.writeheader()
            for i, r in enumerate(sample, 1):
                w.writerow({"row": i, "question": r["question"], "subject": r["subject"],
                            "difficulty": r["difficulty"], "answer": r["answer"]})
        print(f"wrote {args.out}")

    for i, r in enumerate(sample[:args.show], 1):
        print(f"\n[{i}] {r['subject']} / {r['difficulty']}")
        print(f"Q: {r['question']}")
        print(f"A: {' '.join(r['answer'].split())}")


if __name__ == "__main__":
    main()
