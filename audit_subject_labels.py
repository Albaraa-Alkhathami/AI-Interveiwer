"""Find rows whose subject label disagrees with the question's own wording.

Nearest-centroid check over the question embeddings already on disk: each
question is compared with every subject centroid, and a row is a candidate when
another subject's centroid is clearly closer than its own. Read-only; prints a
reviewable list and never writes the dataset.

Usage:
    python audit_subject_labels.py                 # summary + top 30 candidates
    python audit_subject_labels.py --show 100      # longer list
    python audit_subject_labels.py --margin 0.05   # stricter (default 0.03)
    python audit_subject_labels.py --json out.json # machine-readable candidates
"""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent
CSV = BASE / "combined_dataset.csv"
NPY = BASE / "embeddings/questions_BAAI_bge-small-en-v1.5.npy"


def load() -> tuple[list[dict], np.ndarray]:
    rows = list(csv.DictReader(open(CSV, newline="", encoding="utf-8")))
    vectors = np.load(NPY).astype(np.float32)
    if len(vectors) != len(rows):
        raise SystemExit(
            f"FATAL: {len(vectors):,} vectors for {len(rows):,} rows - rebuild the index"
        )
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    return rows, vectors


def centroids(rows: list[dict], vectors: np.ndarray) -> tuple[list[str], np.ndarray]:
    sums: dict[str, np.ndarray] = defaultdict(lambda: np.zeros(vectors.shape[1], np.float32))
    counts: Counter = Counter()
    for row, vec in zip(rows, vectors):
        sums[row["subject"]] += vec
        counts[row["subject"]] += 1
    names = sorted(sums)
    matrix = np.stack([sums[s] / counts[s] for s in names])
    matrix /= np.linalg.norm(matrix, axis=1, keepdims=True)
    return names, matrix


def rank(rows: list[dict], vectors: np.ndarray, margin: float) -> list[dict]:
    names, cent = centroids(rows, vectors)
    col = {s: i for i, s in enumerate(names)}
    sims = vectors @ cent.T
    own = np.array([col[r["subject"]] for r in rows])
    own_sim = sims[np.arange(len(rows)), own]
    sims[np.arange(len(rows)), own] = -np.inf
    best = sims.argmax(axis=1)
    best_sim = sims[np.arange(len(rows)), best]
    out = []
    for i, row in enumerate(rows):
        gap = float(best_sim[i] - own_sim[i])
        if gap < margin:
            continue
        out.append({
            "question": row["question"],
            "subject": row["subject"],
            "difficulty": row["difficulty"],
            "suggested": names[best[i]],
            "gap": round(gap, 3),
            "own_cos": round(float(own_sim[i]), 3),
            "suggested_cos": round(float(best_sim[i]), 3),
        })
    out.sort(key=lambda r: -r["gap"])
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--margin", type=float, default=0.03,
                    help="minimum cosine gap before a row is a candidate")
    ap.add_argument("--show", type=int, default=30, help="candidates to print")
    ap.add_argument("--json", help="write the full candidate list here")
    args = ap.parse_args()

    rows, vectors = load()
    cands = rank(rows, vectors, args.margin)
    print(f"rows: {len(rows):,}  subjects: {len({r['subject'] for r in rows})}")
    print(f"candidates (another subject closer by >= {args.margin}): {len(cands):,} "
          f"({100 * len(cands) / len(rows):.1f}%)")
    by_pair = Counter((c["subject"], c["suggested"]) for c in cands)
    print("\ntop relabel patterns (current -> suggested):")
    for (cur, sug), n in by_pair.most_common(8):
        print(f"  {cur:32} -> {sug:32} {n:5}")
    print(f"\nfirst {min(args.show, len(cands))} candidates:")
    for c in cands[:args.show]:
        print(f"  {c['gap']:.3f} {c['subject'][:26]:26} -> {c['suggested'][:24]:24} "
              f"{c['question'][:70]}")
    if args.json:
        Path(args.json).write_text(json.dumps(cands, indent=1), encoding="utf-8")
        print(f"\nwrote {args.json} ({len(cands):,} candidates)")


if __name__ == "__main__":
    main()
