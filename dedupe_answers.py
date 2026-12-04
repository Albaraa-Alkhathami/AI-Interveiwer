"""Remove duplicate rows mechanically, keeping one representative per cluster.

Two lenses, because they find different defects:

    question    (default) rows whose questions match at 0.98 are the same question asked twice.
                Deleting one costs nothing: the question survives in the representative.
    answer-*    rows whose stripped answer bodies match at 0.98. This mostly finds different
                questions sharing one stock body, so the lens also fixes what may be deleted:
                `answer-question` only deletes when the question matches too, `answer-subject`
                only within one subject, `answer` deletes anything in the cluster.

Templated answers are never chosen as the representative of a question cluster but are still
eligible for deletion when their question duplicates another row: the question survives either
way. Coverage is a hard constraint - 138/138 subject x difficulty cells is part of the brief, so
the last row of a cell is never removed.

Dry run by default; --apply writes the CSV (with a one-off backup).

    python dedupe_answers.py                        # question lens, report only
    python dedupe_answers.py --lens answer          # the answer-body lens, every scope counted
    python dedupe_answers.py --lens answer-subject  # body duplicates inside one subject
    python dedupe_answers.py --apply                # remove the question-lens duplicates
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from collections import Counter
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

import search_app as sa  # noqa: E402
import cluster_duplicates as cd  # noqa: E402

COLS = ["prompt", "question", "answer", "subject", "difficulty", "data_flag"]
MIN_CELL = 1  # never leave a subject x difficulty cell empty
THIN = 20  # a subject below this many questions carries the limited-data flag
FLAG = "limited data (<20 questions)"

# The answer-body lenses, and the deletion scope each one grants.
ANSWER_SCOPES = {"answer-question": "question", "answer-subject": "subject", "answer": "answer"}

# Columns a reviewed list must carry. `measure_semantic_duplication.py --review` writes them;
# a reviewer fills `verdict` with `same` or `distinct`. Applying one needs no embeddings, so the
# read does not cost an index rebuild.
REVIEW_FIELDS = ["drop_index", "drop_question", "keep_index", "keep_question", "similarity",
                 "verdict"]


def cell_counts(rows: list[dict], skip: set[int] | None = None) -> Counter:
    skip = skip or set()
    return Counter((r["subject"], r["difficulty"])
                   for i, r in enumerate(rows) if i not in skip)


def _cell_guard(cell: Counter, rows: list[dict], index: int,
                protected: list[tuple[int, str]]) -> bool:
    """True when the row may go: its cell keeps at least MIN_CELL rows without it.

    The single expression of the coverage constraint; every candidate of every lens goes
    through it, and it spends the cell's allowance as it goes.
    """
    key = (rows[index]["subject"], rows[index]["difficulty"])
    if cell[key] <= MIN_CELL:
        protected.append((index, f"last row in {key[0]} / {key[1]}"))
        return False
    cell[key] -= 1
    return True


def _question_close(qvectors: np.ndarray | None, index: int, kept: int,
                    threshold: float) -> tuple[bool, str]:
    """The star rule: a row stands in for `kept` only when its own question is that close.

    Union-find groups chain (A~B~C with A and C unrelated), and on this dataset that turned 29
    different TameMini-GS questions into one cluster whose worst pair scored 0.954 - deleting on
    the group alone removes questions rather than duplicates. Both lenses call this, so a row is
    judged against the row that will actually be kept, never against a neighbour.
    """
    if qvectors is None:
        return False, "question vectors unavailable"
    similarity = float(qvectors[index] @ qvectors[kept])
    if similarity < threshold:
        return False, f"too far from the kept row: a different question (cos {similarity:.2f})"
    return True, ""


def _question_rank(index: int, specific: set[int], bodies: list[str]) -> tuple[int, int, int]:
    """A specific answer first, then the longest, then dataset order."""
    return (-int(index in specific), -len(bodies[index]), index)


def _body_rank(j: int, bodies: list[str], keep: list[int]) -> tuple[int, int]:
    """The longest specific body, ties to dataset order."""
    return (-len(bodies[j]), keep[j])


def plan_question_removals(rows: list[dict], groups: list[list[int]],
                           specific: set[int], bodies: list[str],
                           qvectors: np.ndarray | None = None,
                           threshold: float = 0.98) -> tuple[list[int], list[tuple[int, str]]]:
    """One row per question cluster: prefer a specific answer, then the longest one."""
    cell = cell_counts(rows)
    removed: list[int] = []
    protected: list[tuple[int, str]] = []
    for group in sorted(groups, key=len, reverse=True):
        ordered = sorted(group, key=lambda i: _question_rank(i, specific, bodies))
        kept = ordered[0]
        for index in ordered[1:]:
            close, reason = _question_close(qvectors, index, kept, threshold)
            if not close:
                protected.append((index, reason))
                continue
            if _cell_guard(cell, rows, index, protected):
                removed.append(index)
    return removed, protected


def plan_answer_removals(rows: list[dict], groups: list[list[int]], keep: list[int],
                         bodies: list[str], scope: str = "question",
                         qvectors: np.ndarray | None = None,
                         qthreshold: float = 0.98) -> tuple[list[int], list[tuple[int, str]]]:
    """One row per answer cluster, with the deletion scope deciding what may go.

    `groups` holds positions in the specific-body list; `keep[j]` maps back to the dataset row.
    """
    if scope not in ("question", "subject", "answer"):
        raise ValueError(f"unknown scope {scope!r}")
    cell = cell_counts(rows)
    removed: list[int] = []
    protected: list[tuple[int, str]] = []
    for group in sorted(groups, key=len, reverse=True):
        ordered = sorted(group, key=lambda j: _body_rank(j, bodies, keep))
        representative = keep[ordered[0]]
        for j in ordered[1:]:
            index = keep[j]
            if (scope == "subject"
                    and rows[index]["subject"] != rows[representative]["subject"]):
                protected.append((index, "different subject from its representative"))
                continue
            if scope == "question":
                close, reason = _question_close(qvectors, index, representative, qthreshold)
                if not close:
                    protected.append((index, reason))
                    continue
            if _cell_guard(cell, rows, index, protected):
                removed.append(index)
    return removed, protected


def load_review(path: Path) -> list[dict]:
    """Read a reviewed deletion list, refusing an unfilled or misspelt verdict."""
    with open(path, encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in REVIEW_FIELDS if c not in (reader.fieldnames or [])]
        if missing:
            raise SystemExit(f"FATAL: {path.name} is missing column(s): {', '.join(missing)}")
        entries = list(reader)
    unknown = {e["verdict"].strip().lower() for e in entries} - {"same", "distinct"}
    if unknown:
        raise SystemExit(f"FATAL: {path.name} has unrecognised verdict(s) {sorted(unknown)}; "
                         f"use same or distinct")
    return entries


def plan_review_removals(rows: list[dict], entries: list[dict]) \
        -> tuple[list[int], list[tuple[int, str]]]:
    """Delete only the rows a reviewer marked `same`, after re-checking their identity.

    The indices come from the review file, so every entry is verified against the dataset it
    was written from: if either question text has moved or changed, the pass stops instead of
    deleting the wrong row. `distinct` entries are the measurement of the band and are kept.
    """
    cell = cell_counts(rows)
    removed: list[int] = []
    protected: list[tuple[int, str]] = []
    seen: set[int] = set()
    for entry in entries:
        if entry["verdict"].strip().lower() != "same":
            continue
        index, keep = int(entry["drop_index"]), int(entry["keep_index"])
        if not 0 <= index < len(rows) or not 0 <= keep < len(rows):
            raise SystemExit(f"FATAL: review row {index} is outside the {len(rows):,}-row dataset")
        if index in seen:
            raise SystemExit(f"FATAL: review row {index} appears twice")
        seen.add(index)
        if rows[index]["question"] != entry["drop_question"]:
            raise SystemExit(f"FATAL: row {index} is {rows[index]['question']!r}, the review "
                             f"file says {entry['drop_question']!r}")
        if rows[keep]["question"] != entry["keep_question"]:
            raise SystemExit(f"FATAL: row {keep} is {rows[keep]['question']!r}, the review "
                             f"file says {entry['keep_question']!r}")
        if _cell_guard(cell, rows, index, protected):
            removed.append(index)
    return removed, protected


def _example_removals(groups: list[list[int]], rank, to_row, removed: list[int],
                      per_group: int = 3, max_groups: int = 5) -> list[tuple[int, int]]:
    """(drop, keep) pairs the planner actually drops, ranked the way it ranks them.

    Only rows in `removed` appear: a row the star rule or the cell guard protects is still a
    member of a group, and printing it as a removal would misdescribe the pass.
    """
    dropped = set(removed)
    pairs: list[tuple[int, int]] = []
    for group in sorted(groups, key=len, reverse=True):
        if len(pairs) >= per_group * max_groups:
            break
        ordered = sorted(group, key=rank)
        pairs.extend((to_row(i), to_row(ordered[0])) for i in ordered[1:1 + per_group]
                     if to_row(i) in dropped)
    return pairs


def report(rows: list[dict], groups: list[list[int]], label: str,
           removed: list[int], protected: list[tuple[int, str]],
           examples: list[tuple[int, int]], show: int) -> None:
    dropped = set(removed)
    before_cells = cell_counts(rows)
    after_cells = cell_counts(rows, dropped)
    before_subjects = Counter(r["subject"] for r in rows)
    after_subjects = Counter(r["subject"] for i, r in enumerate(rows) if i not in dropped)

    print(f"rows                      : {len(rows):,}")
    print(f"{label:<26}: {len(groups):,} clusters "
          f"({sum(len(g) for g in groups):,} rows)")
    print(f"would remove              : {len(removed):,} rows")
    print(f"kept despite a duplicate  : {len(protected):,} rows")

    covered_before = sum(1 for c in before_cells.values() if c > 0)
    covered_after = sum(1 for c in after_cells.values() if c > 0)
    print(f"\ncells covered             : {covered_before}/{len(before_cells)} -> "
          f"{covered_after}/{len(after_cells)}")
    print(f"smallest cell             : {min(before_cells.values())} -> "
          f"{min(after_cells.values())} rows")
    print(f"cells losing rows         : "
          f"{sum(1 for k, v in after_cells.items() if v < before_cells[k]):,}")

    print("\nsubjects (before -> after):")
    for subject, count in before_subjects.most_common():
        delta = count - after_subjects[subject]
        if delta:
            print(f"  {subject:<28} {count:5,} -> {after_subjects[subject]:5,}  (-{delta})")
    print(f"  {'TOTAL':<28} {len(rows):5,} -> {len(rows) - len(dropped):5,}  "
          f"(-{len(dropped)})")

    if protected:
        print("\nkept despite a duplicate, first 5:")
        for index, reason in protected[:5]:
            print(f"  {reason}: {rows[index]['question'][:58]}")

    if show and examples:
        print(f"\nfirst {min(show, len(examples))} removals:")
        for index, keep_index in examples[:show]:
            print(f"  drop: {rows[index]['question'][:66]}")
            print(f"   for: {rows[keep_index]['question'][:66]}")

    print("\nnext: python audit_dataset.py combined_dataset.csv"
          "\n      python clean_answers.py"
          "\n      python build_final_workbook.py")


def recompute_flags(rows: list[dict]) -> int:
    """Set `data_flag` from the surviving rows, returning how many changed.

    Deleting rows can push a subject under the threshold, and a flag left behind would call a
    subject represented when it is thin (or the reverse). The rule lives in one place so the
    column always states what the current file holds.
    """
    counts = Counter(r["subject"] for r in rows)
    changed = 0
    for row in rows:
        flag = FLAG if counts[row["subject"]] < THIN else ""
        if (row.get("data_flag") or "") != flag:
            row["data_flag"] = flag
            changed += 1
    return changed


def apply_removals(rows: list[dict], removed: list[int]) -> Path:
    dropped = set(removed)
    kept = [r for i, r in enumerate(rows) if i not in dropped]
    changed = recompute_flags(kept)
    if changed:
        print(f"data_flag recomputed on {changed:,} rows")
    src = sa.CSV_PATH
    backup = src.with_name("combined_dataset.backup.csv")
    if not backup.exists():
        backup.write_bytes(src.read_bytes())
        print(f"backup written: {backup.name}")
    tmp = src.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(kept)
    os.replace(tmp, src)
    print(f"removed {len(dropped):,} rows -> {src.name} now holds {len(kept):,}")
    return src


def main() -> int:
    ap = argparse.ArgumentParser(description="Remove duplicate rows, keep one per cluster")
    ap.add_argument("--apply", action="store_true", help="write the CSV (dry run otherwise)")
    ap.add_argument("--lens", choices=["question", *ANSWER_SCOPES], default="question",
                    help="what makes two rows duplicates, and for the answer lenses what "
                         "may be deleted (default question)")
    ap.add_argument("--threshold", type=float, default=0.98,
                    help="cosine similarity that makes two items duplicates")
    ap.add_argument("--slot-min-count", type=int, default=25,
                    help="slot-filled skeleton recurrence that counts as a template")
    ap.add_argument("--opening-min-count", type=int, default=50,
                    help="verbatim sentence recurrence that counts as a template")
    ap.add_argument("--answer-prefix", type=int, default=200,
                    help="characters of the stripped body to embed")
    ap.add_argument("--show", type=int, default=5, help="example removals to print")
    ap.add_argument("--review", metavar="FILE",
                    help="apply a reviewed deletion list (drop_index/keep_index/verdict); "
                         "needs no embeddings")
    args = ap.parse_args()

    rows, _ = sa.load_dataset()

    if args.review:
        entries = load_review(Path(args.review))
        verdicts = Counter(e["verdict"].strip().lower() for e in entries)
        removed, protected = plan_review_removals(rows, entries)
        before = cell_counts(rows)
        after = cell_counts(rows, set(removed))
        print(f"rows                      : {len(rows):,}")
        print(f"reviewed pairs            : {len(entries):,} (same {verdicts['same']:,}, "
              f"distinct {verdicts['distinct']:,})")
        print(f"would remove              : {len(removed):,} rows")
        print(f"kept despite a duplicate  : {len(protected):,} rows (coverage guard)")
        print(f"cells covered             : "
              f"{sum(1 for v in before.values() if v)}/{len(before)} -> "
              f"{sum(1 for v in after.values() if v)}/{len(after)}")
        print(f"smallest cell             : {min(after.values())} rows")
        for index, reason in protected:
            print(f"  {reason}: {rows[index]['question'][:58]}")
        if args.apply:
            apply_removals(rows, removed)
        else:
            print(f"\ndry run: nothing written (use --apply --review {args.review} to remove "
                  f"these {len(removed):,} rows)")
        return 0

    answers = [r["answer"] for r in rows]

    print("question vectors: building or loading the index")
    qvectors = sa.build_index(rows)

    bodies, info = cd.strip_template_sentences(answers, args.opening_min_count,
                                               args.slot_min_count,
                                               [r["subject"] for r in rows])
    keep = info["keep"]
    print(f"rows: {len(rows):,} | fully templated (never the representative): "
          f"{info['rows_fully_templated']:,}")

    scope = ANSWER_SCOPES.get(args.lens)
    if scope is None:
        specific = set(keep)
        groups = cd.pair_clusters(qvectors, args.threshold)
        removed, protected = plan_question_removals(rows, groups, specific, bodies,
                                                    qvectors, args.threshold)
        examples = _example_removals(groups, lambda i: _question_rank(i, specific, bodies),
                                     lambda i: i, removed)
        report(rows, groups, "question clusters", removed, protected, examples, args.show)
    else:
        body_vectors, source = cd.body_vectors(
            [bodies[i] for i in keep], args.answer_prefix,
            args.opening_min_count, args.slot_min_count)
        print(f"body vectors: {source} for {len(keep):,} specific answers")
        groups = cd.pair_clusters(body_vectors, args.threshold)

        counts = {each: len(plan_answer_removals(rows, groups, keep, bodies, each,
                                                 qvectors, args.threshold)[0])
                  for each in ("question", "subject", "answer")}
        print("\nwhat each answer-basis scope would remove:")
        for each, count in counts.items():
            print(f"  {each:<8} {count:5,} rows")
        print()

        removed, protected = plan_answer_removals(rows, groups, keep, bodies, scope,
                                                  qvectors, args.threshold)
        examples = _example_removals(groups, lambda j: _body_rank(j, bodies, keep),
                                     keep.__getitem__, removed)
        report(rows, groups, f"answer clusters (scope {scope})",
               removed, protected, examples, args.show)

    if args.apply:
        apply_removals(rows, removed)
    else:
        print(f"\ndry run: nothing written (use --apply --lens {args.lens} to remove "
              f"these {len(removed):,} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
