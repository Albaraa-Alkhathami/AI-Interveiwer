#!/usr/bin/env python3
"""Measure semantic duplication across the whole question corpus, at several thresholds.

`DATA_LIMITATIONS.md` section 11 admitted that paraphrase duplication below the 0.98
star rule was never measured across the file, only found in the clusters the dedupe pass
happened to visit. This measures it with the cached question embeddings: no API calls, no
tokens, no writes to the dataset.

It reports, for each threshold, what the two possible rules would remove:

  star rule    a row goes only when it is within the threshold of a row already kept
               (the rule `dedupe_answers.py` applies, in dataset order here)
  union-find   every pair within the threshold joins one group and the group keeps one row.
               Chaining makes this remove more, including rows whose own nearest match is
               far below the threshold ("What was your role in X?" linked to "What are the
               applications of X?" through an intermediate row).

    python measure_semantic_duplication.py
    python measure_semantic_duplication.py --thresholds 0.90,0.95,0.98 --top 5
    python measure_semantic_duplication.py --json semantic_duplication.json
    python measure_semantic_duplication.py --review 0.95 --review-csv review.csv

The review list names, for every row the star rule would delete, the kept row that displaces
it, the cosine between them and both questions in full. A reviewer fills the `verdict` column
with `same` or `distinct`; `dedupe_answers.py --review` then deletes only the `same` rows.

Read-only: it loads `embeddings/questions_*.npy` through `search_app.build_index`, which
refuses a stale cache rather than reading the wrong rows.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

import search_app as sa  # noqa: E402

DEFAULT_THRESHOLDS = (0.80, 0.90, 0.95, 0.98)


def scan(vectors: np.ndarray, min_threshold: float, chunk: int = 512):
    """Per-row nearest-neighbour similarity, and every pair at or above `min_threshold`.

    Returns (nearest, left, right, sims). The matrix is processed in blocks so a 23,513 x
    23,513 product never exists in memory. Each pair is recorded once (lower index first);
    the nearest-neighbour value still covers every column, so a row whose closest match has
    a lower index is not reported as unmatched.
    """
    n = vectors.shape[0]
    nearest = np.zeros(n, dtype=np.float32)
    left, right, sims = [], [], []
    columns = np.arange(n)

    for start in range(0, n, chunk):
        stop = min(start + chunk, n)
        block = vectors[start:stop] @ vectors.T  # cosine: the cache is L2-normalised
        rows = np.arange(start, stop)
        block[np.arange(stop - start), rows] = -np.inf  # a row is not its own neighbour
        nearest[start:stop] = block.max(axis=1)
        block[rows[:, None] >= columns[None, :]] = -np.inf  # keep the upper triangle only
        i, j = np.nonzero(block >= min_threshold)
        if i.size:
            left.append(rows[i].astype(np.int32))
            right.append(j.astype(np.int32))
            sims.append(block[i, j].astype(np.float32))

    if not left:
        empty = np.empty(0, dtype=np.int32)
        return nearest, empty, empty, np.empty(0, dtype=np.float32)
    return (nearest, np.concatenate(left), np.concatenate(right),
            np.concatenate(sims))


def pairs_at(left: np.ndarray, right: np.ndarray, sims: np.ndarray,
             threshold: float) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    mask = sims >= threshold
    return np.nonzero(mask)[0], left[mask], right[mask], sims[mask]


def adjacency(n: int, left: np.ndarray, right: np.ndarray, sims: np.ndarray,
              threshold: float) -> list[list[int]]:
    neighbours: list[list[int]] = [[] for _ in range(n)]
    for i, j in zip(left[sims >= threshold], right[sims >= threshold]):
        neighbours[int(i)].append(int(j))
        neighbours[int(j)].append(int(i))
    return neighbours


def star_rule(n: int, left: np.ndarray, right: np.ndarray, sims: np.ndarray,
              threshold: float) -> np.ndarray:
    """Keep a row unless it is within `threshold` of a row already kept, in dataset order.

    The order matters: deleting a representative changes what later rows are compared
    against, which is why this pass is not idempotent and why the rule is reported rather
    than run automatically.
    """
    neighbours = adjacency(n, left, right, sims, threshold)
    kept = np.ones(n, dtype=bool)
    for row in range(n):
        for other in neighbours[row]:
            if other < row and kept[other]:
                kept[row] = False
                break
    return kept


def components(n: int, left: np.ndarray, right: np.ndarray, sims: np.ndarray,
               threshold: float) -> list[int]:
    """Size of every connected group at `threshold`, largest first."""
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i, j in zip(left[sims >= threshold], right[sims >= threshold]):
        a, b = find(int(i)), find(int(j))
        if a != b:
            parent[b] = a
    sizes = Counter(find(x) for x in range(n))
    return sorted(sizes.values(), reverse=True)


def review_rows(rows: list[dict], vectors: np.ndarray,
                threshold: float) -> list[dict]:
    """One entry per row the star rule deletes, with the kept row that displaces it.

    A deleted row always has a kept neighbour at a lower index (that is what the star rule
    tests), so the partner reported is the closest such neighbour. That is the pair a
    reviewer has to judge: the deleted question against the one that survives.
    """
    _nearest, left, right, sims = scan(vectors, threshold)
    kept = star_rule(len(rows), left, right, sims, threshold)
    best: dict[int, tuple[int, float]] = {}
    for i, j, similarity in zip(left, right, sims):
        # scan records each pair lower index first, and the star rule only ever deletes the
        # later row, so the deletable member is `j` and its displacing row is `i`.
        i, j = int(i), int(j)
        if not kept[i] or kept[j]:
            continue
        if j not in best or similarity > best[j][1]:
            best[j] = (i, float(similarity))

    out = []
    for index in sorted(best):
        keep, similarity = best[index]
        drop = rows[index]
        survivor = rows[keep]
        out.append({
            "drop_index": index,
            "drop_question": drop["question"],
            "drop_subject": drop["subject"],
            "drop_difficulty": drop["difficulty"],
            "keep_index": keep,
            "keep_question": survivor["question"],
            "keep_subject": survivor["subject"],
            "keep_difficulty": survivor["difficulty"],
            "similarity": round(similarity, 4),
            "verdict": "",
        })
    return out


def percentiles(values: np.ndarray) -> dict[str, float]:
    marks = (50, 90, 99, 99.9)
    return {f"p{mark}": round(float(np.percentile(values, mark)), 4) for mark in marks} | {
        "max": round(float(values.max()), 4)}


def measure(vectors: np.ndarray, thresholds=DEFAULT_THRESHOLDS) -> dict:
    lowest = min(thresholds)
    nearest, left, right, sims = scan(vectors, lowest)
    results = {
        "rows": int(vectors.shape[0]),
        "pairs_recorded_at": lowest,
        "pairs_recorded": int(left.size),
        "nearest": percentiles(nearest),
        "thresholds": [],
    }
    for threshold in thresholds:
        _idx, l, r, s = pairs_at(left, right, sims, threshold)
        kept = star_rule(int(vectors.shape[0]), l, r, s, threshold)
        groups = components(int(vectors.shape[0]), l, r, s, threshold)
        grouped = [size for size in groups if size > 1]
        results["thresholds"].append({
            "threshold": threshold,
            "pairs": int(l.size),
            "rows_with_a_neighbour": int(np.unique(np.concatenate([l, r])).size) if l.size else 0,
            "groups": len(grouped),
            "rows_in_groups": int(sum(grouped)),
            "largest_group": int(grouped[0]) if grouped else 1,
            "star_rule_deletable": int((~kept).sum()),
        })
    return results


def print_report(stats: dict) -> None:
    print(f"rows                     : {stats['rows']:,}")
    print(f"pairs at >= {stats['pairs_recorded_at']:.2f}    : {stats['pairs_recorded']:,}")
    marks = stats["nearest"]
    print(f"nearest-neighbour cosine : p50 {marks['p50']:.3f}  p90 {marks['p90']:.3f}  "
          f"p99 {marks['p99']:.3f}  p99.9 {marks['p99.9']:.3f}  max {marks['max']:.3f}")
    print()
    print("| threshold | pairs | rows with a neighbour | groups | rows in groups | largest "
          "| star-rule deletable |")
    print("|---:|---:|---:|---:|---:|---:|---:|")
    for row in stats["thresholds"]:
        print(f"| {row['threshold']:.2f} | {row['pairs']:,} | {row['rows_with_a_neighbour']:,} "
              f"| {row['groups']:,} | {row['rows_in_groups']:,} | {row['largest_group']:,} "
              f"| **{row['star_rule_deletable']:,}** |")


def main() -> int:
    ap = argparse.ArgumentParser(description="Measure semantic duplication at several thresholds")
    ap.add_argument("--thresholds", default=",".join(str(t) for t in DEFAULT_THRESHOLDS),
                    help="comma-separated cosine thresholds")
    ap.add_argument("--top", type=int, default=0,
                    help="print the N closest pairs at the highest threshold")
    ap.add_argument("--json", metavar="FILE", help="write the measurement as JSON")
    ap.add_argument("--review", type=float, metavar="COSINE",
                    help="write the star-rule deletion list at this threshold for review")
    ap.add_argument("--review-csv", default="semantic_duplicates_review.csv",
                    help="where --review writes the list")
    args = ap.parse_args()

    thresholds = tuple(sorted(float(t) for t in args.thresholds.split(",")))
    rows, _meta = sa.load_dataset()
    vectors = sa.build_index(rows)
    if vectors.shape[0] != len(rows):
        sys.exit(f"FATAL: {vectors.shape[0]:,} vectors for {len(rows):,} rows - rebuild the index")

    stats = measure(vectors, thresholds)
    print_report(stats)

    if args.top:
        nearest, left, right, sims = scan(vectors, max(thresholds))
        order = np.argsort(-sims)[: args.top]
        print(f"\nclosest pairs at >= {max(thresholds):.2f}:")
        for k in order:
            i, j = int(left[k]), int(right[k])
            print(f"  {sims[k]:.4f}  {rows[i]['subject']} | {rows[i]['question'][:70]}")
            print(f"          {rows[j]['subject']} | {rows[j]['question'][:70]}")

    if args.json:
        out = Path(args.json)
        out.write_text(json.dumps(stats, indent=2), encoding="utf-8")
        print(f"\nwrote {out.name}")

    if args.review is not None:
        entries = review_rows(rows, vectors, args.review)
        out = Path(args.review_csv)
        with open(out, "w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(entries[0]) if entries else
                                    ["drop_index", "verdict"])
            writer.writeheader()
            writer.writerows(entries)
        print(f"\nwrote {out.name}: {len(entries):,} rows the star rule deletes at "
              f"{args.review:.2f}, with the kept row that displaces each")
    return 0


if __name__ == "__main__":
    sys.exit(main())
