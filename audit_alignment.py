"""Find answers that do not address their own question.

Two stages, because embedding 23,513 answers costs minutes while the tail is
small:

1. lexical screen (free, instant) - TF-IDF cosine between each question and its
   own answer, plus the share of the question's content terms the answer reuses.
   This ranks all rows and proposes a tail; it is a screen, not a verdict, since
   a good answer can reuse almost none of the question's wording.
2. semantic confirmation (`--embed N`) - the N worst-screened pairs are embedded
   with the same model the index uses, and ranked by true cosine.

Read-only: prints a reviewable list, writes nothing except `--json`.

Usage:
    python audit_alignment.py                              # screen only, worst 25
    python audit_alignment.py --embed 300 --top 25         # screen + confirm tail
    python audit_alignment.py --embed 300 --json out.json  # machine-readable
"""
import argparse
import csv
import json
import math
import re
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent
CSV = BASE / "combined_dataset.csv"

STOP = set("""a an the and or but if then than that this these those of in on at to for with from
by as is are was were be been being it its i you we they he she my your our their not no so do does
did doing have has had will would can could should may might must about into over under more most
some any all each other such what which who whom when where why how there here also just very""".split())


def terms(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9+#]+", (text or "").lower())
            if len(w) > 1 and w not in STOP]


def cosine(a: Counter, b: Counter, na: float, nb: float) -> float:
    if not na or not nb:
        return 0.0
    return sum(a[t] * b[t] for t in a.keys() & b.keys()) / (na * nb)


def screen(rows: list[dict]) -> list[dict]:
    df: Counter = Counter()
    q_terms = []
    for row in rows:
        t = set(terms(row["question"]))
        q_terms.append(t)
        df.update(t)
    n = len(rows)
    idf = {w: math.log((1 + n) / (1 + c)) + 1.0 for w, c in df.items()}

    def vec(text_terms) -> tuple[Counter, float]:
        v = Counter({t: idf.get(t, 1.0) for t in text_terms})
        return v, math.sqrt(sum(x * x for x in v.values()))

    out = []
    for row, qt in zip(rows, q_terms):
        qv, qn = vec(qt)
        at = terms(row["answer"])
        av, an = vec(at)
        cover = len(qt & set(at)) / len(qt) if qt else 0.0
        out.append({
            "question": row["question"],
            "subject": row["subject"],
            "difficulty": row["difficulty"],
            "answer": row["answer"],
            "lexical": round(cosine(qv, av, qn, an), 4),
            "coverage": round(cover, 3),
        })
    out.sort(key=lambda r: (r["lexical"], r["coverage"]))
    return out


def confirm(cands: list[dict], embed_n: int) -> list[dict]:
    from search_app import Embedder

    emb = Embedder()
    tail = cands[:embed_n]
    q_vecs = __import__("numpy").vstack(list(emb.encode([c["question"] for c in tail])))
    a_vecs = __import__("numpy").vstack(list(emb.encode([c["answer"] for c in tail])))
    sims = (q_vecs * a_vecs).sum(axis=1)
    for c, s in zip(tail, sims):
        c["semantic"] = round(float(s), 4)
    tail.sort(key=lambda r: r["semantic"])
    return tail


def report(rows: list[dict], top: int, label: str) -> None:
    print(f"\nworst {min(top, len(rows))} by {label}:")
    for r in rows[:top]:
        key = r.get("semantic")
        head = f"  sem={key:.3f} " if key is not None else "  "
        print(f"{head}lex={r['lexical']:.3f} cover={r['coverage']:.2f} "
              f"[{r['subject'][:22]}/{r['difficulty'][:6]}]")
        print(f"    Q: {r['question'][:96]}")
        print(f"    A: {' '.join(r['answer'].split())[:170]}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--top", type=int, default=25, help="rows to print")
    ap.add_argument("--embed", type=int, default=0,
                    help="confirm this many worst-screened rows with the embedding model")
    ap.add_argument("--json", help="write the resulting list here")
    ap.add_argument("--exclude-boilerplate", action="store_true",
                    help="drop the templated answer pool, whose mismatch is already known")
    ap.add_argument("--exclude-family", type=int, default=0,
                    help="drop rows whose first 80 characters are shared by N+ answers")
    args = ap.parse_args()

    rows = list(csv.DictReader(open(CSV, newline="", encoding="utf-8")))
    print(f"rows: {len(rows):,}")
    if args.exclude_boilerplate:
        import regenerate_answers as ra
        skip = {" ".join(t["question"].split()).lower()
                for t in ra.pick_targets(rows, only_template=True)}
        before = len(rows)
        rows = [r for r in rows if " ".join(r["question"].split()).lower() not in skip]
        print(f"boilerplate pool excluded: {before - len(rows):,} rows, {len(rows):,} left")
    if args.exclude_family:
        families: Counter = Counter(" ".join(r["answer"].split())[:80] for r in rows)
        before = len(rows)
        rows = [r for r in rows
                if families[" ".join(r["answer"].split())[:80]] < args.exclude_family]
        print(f"opening-template families (>= {args.exclude_family} rows) excluded: "
              f"{before - len(rows):,} rows, {len(rows):,} left")
    ranked = screen(rows)
    lex = sorted(r["lexical"] for r in ranked)
    if lex:
        q = lambda p: lex[min(len(lex) - 1, int(p * len(lex)))]
        print(f"lexical cosine: p1={q(0.01):.3f} p5={q(0.05):.3f} p25={q(0.25):.3f} "
              f"median={q(0.5):.3f} p95={q(0.95):.3f}")
        print(f"zero-overlap rows (no question term in answer): "
              f"{sum(1 for r in ranked if r['coverage'] == 0):,}")

    final = ranked
    if args.embed:
        print(f"embedding the worst {args.embed:,} pairs for confirmation...")
        final = confirm(ranked, args.embed)
        sem = sorted(r["semantic"] for r in final)
        qs = lambda p: sem[min(len(sem) - 1, int(p * len(sem)))]
        print(f"semantic cosine over that tail: min={sem[0]:.3f} p10={qs(0.1):.3f} "
              f"median={qs(0.5):.3f} max={sem[-1]:.3f}")
        report(final, args.top, "semantic cosine")
    else:
        report(final, args.top, "lexical cosine")
    if args.json:
        Path(args.json).write_text(json.dumps(final[:args.top], indent=1), encoding="utf-8")
        print(f"\nwrote {args.json}")


if __name__ == "__main__":
    main()
