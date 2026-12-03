"""Measure the semantic search prototype against a labelled query set.

Three kinds of query, because one metric cannot answer three different
questions:

- `exact` - the text of a known question, whose own row is the gold answer.
  This is a ceiling and a wiring check: the index, the query prefix and the
  ranking should put that row first. It says nothing about how a person would
  phrase a question.
- `plausible` - a question written the way someone would actually ask it, with
  the subject it ought to return. Judged on the top-1 subject, not on an exact
  row, because several rows can answer the same question.
- `absent` - a topic the corpus does not cover (cooking, medicine, travel). The
  prototype currently always returns k rows, so these measure how much the
  top score separates "nothing fits" from "here is your answer".

Read-only: prints a report, optionally writes `--json`.

Usage:
    python evaluate_retrieval.py
    python evaluate_retrieval.py --k 10 --json out.json
    python evaluate_retrieval.py --sweep          # threshold table
"""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np

import search_app as sa

BASE = Path(__file__).resolve().parent
QUERIES = BASE / "retrieval_queries.csv"


def norm(text: str) -> str:
    return " ".join((text or "").split())


def rank_of(results: list[dict], gold: str) -> int | None:
    gold = norm(gold).lower()
    for i, r in enumerate(results, 1):
        if norm(r["question"]).lower() == gold:
            return i
    return None


def pct(n: int, d: int) -> str:
    return f"{100 * n / d:.0f}%" if d else "n/a"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--k", type=int, default=10, help="results per query (default 10)")
    ap.add_argument("--csv", default=str(QUERIES), help="labelled query set")
    ap.add_argument("--sweep", action="store_true", help="print the threshold table")
    ap.add_argument("--show", type=int, default=0, help="print this many misses per kind")
    ap.add_argument("--json", help="write the report here")
    args = ap.parse_args()

    queries = list(csv.DictReader(open(Path(args.csv), newline="", encoding="utf-8")))
    rows, _ = sa.load_dataset()
    vectors = sa.build_index(rows)
    embedder = sa.Embedder()

    exact, plausible, absent = [], [], []
    for q in queries:
        qvec = embedder.encode_one(sa.QUERY_PREFIX + q["query"])
        scores = vectors @ qvec
        order = np.argsort(-scores)[: args.k]
        res = [{**rows[i], "score": float(scores[i])} for i in order]
        top = res[0]["score"] if res else 0.0
        mean_all, std_all = float(scores.mean()), float(scores.std()) or 1.0
        sig = {
            "abs": top,
            "gap12": top - (res[1]["score"] if len(res) > 1 else 0.0),
            "gapmean": top - mean_all,
            "z": (top - mean_all) / std_all,
        }
        if q["kind"] == "exact":
            exact.append({**q, "rank": rank_of(res, q["expected"]), "top": top, "sig": sig})
        elif q["kind"] == "plausible":
            ok = bool(res) and res[0]["subject"] == q["expected"]
            plausible.append({**q, "hit": ok, "top": top, "sig": sig,
                              "got": res[0]["subject"] if res else None,
                              "got_q": res[0]["question"] if res else None})
        else:
            absent.append({**q, "top": top, "sig": sig,
                           "got_q": res[0]["question"] if res else None})

    print(f"\nquery set: {len(queries)} queries "
          f"({len(exact)} exact, {len(plausible)} plausible, {len(absent)} absent), k={args.k}")

    if exact:
        hit1 = sum(1 for e in exact if e["rank"] == 1)
        hitk = sum(1 for e in exact if e["rank"])
        mrr = sum(1 / e["rank"] for e in exact if e["rank"]) / len(exact)
        print(f"\nexact   top-1 {hit1}/{len(exact)} ({pct(hit1, len(exact))})   "
              f"top-{args.k} {hitk}/{len(exact)} ({pct(hitk, len(exact))})   MRR {mrr:.3f}")

    if plausible:
        hit = sum(1 for p in plausible if p["hit"])
        print(f"plausible subject@1 {hit}/{len(plausible)} ({pct(hit, len(plausible))})")
        for p in plausible[: args.show]:
            if not p["hit"]:
                print(f"  MISS [{p['expected']}] {p['query'][:70]}")
                print(f"       got [{p['got']}] {(p['got_q'] or '')[:70]}")

    if absent:
        scores = np.array([a["top"] for a in absent])
        print(f"absent  top score min {scores.min():.3f}  median {np.median(scores):.3f}  "
              f"max {scores.max():.3f}")
        for a in absent[: args.show]:
            print(f"  [{a['top']:.3f}] {a['query'][:62]} -> {(a['got_q'] or '')[:58]}")

    if args.sweep:
        def sep(signal: str) -> None:
            pool = [x["sig"][signal] for x in absent + plausible + exact]
            lo, hi = min(pool), max(pool)
            best = None
            for t in np.linspace(lo, hi, 201):
                tpr = sum(1 for x in plausible if x["sig"][signal] >= t) / max(1, len(plausible))
                tnr = sum(1 for x in absent if x["sig"][signal] < t) / max(1, len(absent))
                exact_tpr = sum(1 for x in exact if x["sig"][signal] >= t) / max(1, len(exact))
                score = tpr + tnr
                if best is None or score > best[0]:
                    best = (score, t, tpr, tnr, exact_tpr)
            _, t, tpr, tnr, e = best
            print(f"  {signal:8} best t={t:6.3f}  plausible>=t {pct(round(tpr*len(plausible)), len(plausible))}"
                  f"  exact>=t {pct(round(e*len(exact)), len(exact))}  absent<t {pct(round(tnr*len(absent)), len(absent))}")

        print()
        print("no-match signal separation (each signal picks its own best threshold):")
        for signal in ("abs", "gap12", "gapmean", "z"):
            sep(signal)

    if args.json:
        Path(args.json).write_text(json.dumps(
            {"k": args.k, "exact": exact, "plausible": plausible, "absent": absent},
            indent=1), encoding="utf-8")
        print(f"\nwrote {args.json}")


if __name__ == "__main__":
    main()
