#!/usr/bin/env python3
"""Per-row provenance sidecar for combined_dataset.csv.

    python build_provenance.py                   # committed evidence only
    python build_provenance.py --local-snapshots # adds the owner's local backups
    python build_provenance.py --summary         # counts, write nothing

Writes dataset_provenance.csv: one row per dataset row, in dataset order.

    question_sha1,question_origin,answer_origin

`question_sha1` is the SHA-1 of the normalised question (lowercased, whitespace
collapsed), so the sidecar joins without duplicating 3 MB of question text:

    key = lambda t: hashlib.sha1(" ".join(t.lower().split()).encode()).hexdigest()

An origin names the file that holds this exact question, or this exact answer
under this same question. Sources are checked in the order listed below and the
first hit wins; `unknown` means no committed file holds the text. Answer matching
is per question on purpose: the same sentence appearing under a different
question is not evidence that this row came from there.

The model, date and prompt version are not in the sidecar itself: an answer named in
the committed run log (`generation_runs.csv`, written by the two generators) gets the
origin `run_log`, and that log row holds `model`, `timestamp`, `prompt_version` and
`run_id` for the same question hash. Join the two on `question_sha1`. Rows written
before the log existed stay `unknown`: guessing a model from a file date would be
worse than saying so. See DATA_CARD.md for the measured size of that gap.

`--local-snapshots` adds the two pre-clean copies that exist only on the owner's
machine (`combined_dataset_original_backup.csv`, `combined_dataset_before_cleanup.csv`)
and writes dataset_provenance.local.csv instead, so the committed sidecar never
contains labels a clone cannot reproduce. Those labels are prefixed `local_`.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import zipfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import run_log

BASE = Path(__file__).resolve().parent
CSV_PATH = BASE / "combined_dataset.csv"
OUT_PATH = BASE / "dataset_provenance.csv"
LOCAL_OUT_PATH = BASE / "dataset_provenance.local.csv"

FIELDS = ["question_sha1", "question_origin", "answer_origin"]


def normalise(text) -> str:
    return " ".join((text or "").lower().split())


# One implementation, shared with run_log.py, because the sidecar and the log must join
# on the same key; check_freshness.py imports this name.
question_sha1 = run_log.question_sha1


@dataclass(frozen=True)
class Source:
    """One file the sidecar may credit, with the columns that hold the text."""

    name: str
    path: str
    question_col: str
    answer_col: str | None = None
    encoding: str = "utf-8-sig"
    member: str | None = None


# Committed files, in precedence order. The corpora come before the generated
# pool so a question that was later regenerated is still credited to where its
# text first appeared.
QUESTION_SOURCES = [
    Source("interview_forge_v3", "datasets/interview_forge_v3_complete.csv", "question"),
    Source("interviews_dataset_json", "datasets/interviews_dataset.json", "response"),
    Source("interview_questions", "datasets/interview_questions.csv", "question", "answer"),
    Source("huy_interview_dataset", "datasets/huy_interview_dataset.csv", "instruction", "answer"),
    Source("software_questions", "datasets/archive (1).zip", "Question", "Answer",
           encoding="cp1252", member="Software Questions.csv"),
    Source("generated_questions", "questions_generated_all.csv", "question", "answer"),
]

# Rewrite batches whose review files are committed. Only these two are tracked;
# the rest of the answers_*.csv files are gitignored scratch and must not appear
# in a committed sidecar.
REWRITE_SOURCES = [
    Source("answers_regenerated", "answers_regenerated.csv", "question", "new_answer"),
    Source("answers_suspicious", "answers_suspicious.csv", "question", "new_answer"),
]

# Local-only snapshots, used with --local-snapshots.
LOCAL_SOURCES = [
    Source("local_pre_merge_snapshot", "combined_dataset_original_backup.csv", "question", "answer"),
    Source("local_pre_clean_snapshot", "combined_dataset_before_cleanup.csv", "question", "answer"),
]


def read_rows(source: Source) -> list[dict]:
    path = BASE / source.path
    if source.path.endswith(".json"):
        return [row for row in json.loads(path.read_text(encoding=source.encoding))
                if isinstance(row, dict)]
    if source.member:
        with zipfile.ZipFile(path) as bundle:
            text = bundle.read(source.member).decode(source.encoding)
        return list(csv.DictReader(io.StringIO(text)))
    with open(path, encoding=source.encoding, newline="") as fh:
        return list(csv.DictReader(fh))


def index_source(source: Source) -> tuple[str, set[str], dict[str, set[str]]]:
    """Return (name, question set, {normalised question: answers})."""
    rows = read_rows(source)
    questions: set[str] = set()
    answers: dict[str, set[str]] = {}
    for row in rows:
        question = normalise(row.get(source.question_col))
        if not question:
            continue
        questions.add(question)
        answer = normalise(row.get(source.answer_col)) if source.answer_col else ""
        if answer:
            answers.setdefault(question, set()).add(answer)
    return source.name, questions, answers


def build(dataset_rows: list[dict], question_sources, answer_sources,
          run_records: dict[str, dict] | None = None) -> list[dict]:
    """Classify each row against the sources, first match wins.

    The run log is checked first for answers: it is the only per-row record of which
    model wrote the text, so it outranks a review CSV it also produced. It never credits
    a question, because a rewrite batch did not write the question it answers.
    """
    q_index = [index_source(s) for s in question_sources]
    a_index = [index_source(s) for s in answer_sources]
    run_records = run_records or {}

    records = []
    for row in dataset_rows:
        question = normalise(row["question"])
        answer = normalise(row["answer"])
        q_name = next((name for name, questions, _ in q_index if question in questions), "unknown")
        key = question_sha1(row["question"])
        a_name = (run_log.ORIGIN if key in run_records else
                  next((name for name, _, answers in a_index
                        if answer in answers.get(question, ())), "unknown"))
        records.append({
            "question_sha1": question_sha1(row["question"]),
            "question_origin": q_name,
            "answer_origin": a_name,
        })
    return records


def summarise(records: list[dict]) -> dict:
    return {
        "rows": len(records),
        "question_origin": Counter(r["question_origin"] for r in records),
        "answer_origin": Counter(r["answer_origin"] for r in records),
        "question_unknown": sum(1 for r in records if r["question_origin"] == "unknown"),
        "answer_unknown": sum(1 for r in records if r["answer_origin"] == "unknown"),
    }


def print_summary(stats: dict) -> None:
    print(f"rows                     : {stats['rows']:,}")
    print(f"questions with no source : {stats['question_unknown']:,}")
    for name, n in stats["question_origin"].most_common():
        print(f"  question <- {name:<24} {n:6,}")
    print(f"answers with no source   : {stats['answer_unknown']:,}")
    for name, n in stats["answer_origin"].most_common():
        print(f"  answer   <- {name:<24} {n:6,}")


def write_sidecar(path: Path, records: list[dict]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(records)


def main() -> int:
    ap = argparse.ArgumentParser(description="Build the per-row provenance sidecar")
    ap.add_argument("--out", help=f"output CSV (default {OUT_PATH.name})")
    ap.add_argument("--local-snapshots", action="store_true",
                    help="also credit the owner's local pre-clean copies")
    ap.add_argument("--summary", action="store_true", help="print counts and write nothing")
    ap.add_argument("--run-log", default=run_log.DEFAULT_PATH.name,
                    help="committed per-row run log to credit (default generation_runs.csv)")
    args = ap.parse_args()

    with open(CSV_PATH, encoding="utf-8-sig", newline="") as fh:
        dataset_rows = list(csv.DictReader(fh))

    answer_sources = QUESTION_SOURCES + REWRITE_SOURCES
    if args.local_snapshots:
        answer_sources = answer_sources + LOCAL_SOURCES
    run_records = run_log.load(BASE / args.run_log)
    print(f"run log entries           : {len(run_records):,}")
    records = build(dataset_rows, QUESTION_SOURCES, answer_sources, run_records)
    stats = summarise(records)
    print_summary(stats)
    if args.summary:
        return 0

    out = Path(args.out) if args.out else (LOCAL_OUT_PATH if args.local_snapshots else OUT_PATH)
    write_sidecar(out, records)
    print(f"wrote {out.name}: {len(records):,} rows, {out.stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
