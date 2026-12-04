#!/usr/bin/env python3
"""Fail when a committed artefact no longer matches combined_dataset.csv.

    python check_freshness.py            # all checks, exit 1 on any mismatch
    python check_freshness.py --workbook
    python check_freshness.py --provenance
    python check_freshness.py --index
    python check_freshness.py --record   # after search_app.py --rebuild

Two things drift silently when the dataset changes.

`final_dataset.xlsx` is committed next to the CSV, so a stale workbook ships old
rows to the reader. The check compares the All Questions sheet against the rows
`build_final_workbook.prepare()` would write now, which is why any dataset edit
(including an answer-only one) needs a workbook rebuild.

`dataset_provenance.csv` is derived from the same rows, keyed by the hash of each
question, so a question edit or a reordering makes it stale in a way that is
invisible by reading it. The check compares the hashes in dataset order; the
origin labels are not re-derived here, because they depend on evidence files and
their precedence rather than on the dataset alone.

The embedding cache is not committed. `index_fingerprint.txt` records the
subject+question hash the cache was built from; a question, subject or row-order
edit changes that hash and fails here instead of leaving an index whose vectors
no longer line up with the rows. Answer-only edits leave the fingerprint valid
and need no rebuild.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import openpyxl

BASE = Path(__file__).resolve().parent
CSV_PATH = BASE / "combined_dataset.csv"
XLSX_PATH = BASE / "final_dataset.xlsx"
STAMP_PATH = BASE / "index_fingerprint.txt"
PROV_PATH = BASE / "dataset_provenance.csv"
PROV_FIELDS = ["question_sha1", "question_origin", "answer_origin"]

SHEET = "All Questions"
HEADER_ROW = 4
FIRST_ROW = 5
HEADER = ["prompt", "question", "answer", "subject", "difficulty",
          "source", "copies_found", "data_flag"]


def cell_text(value) -> str:
    return "" if value is None else str(value).strip()


def words(value) -> str:
    """Compare content, not layout.

    Git archive with core.autocrlf converts the CSV to CRLF, which lands inside
    quoted multi-line fields as well; the workbook holds the LF text. Line endings
    and repeated spaces are not staleness, so both sides are normalised before the
    comparison.
    """
    return " ".join(cell_text(value).split())


def sheet_rows(xlsx_path: Path) -> tuple[list[str], list[list[str]]]:
    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    try:
        if SHEET not in wb.sheetnames:
            raise SystemExit(f"FATAL: {xlsx_path.name} has no {SHEET!r} sheet")
        rows = wb[SHEET].iter_rows(min_row=HEADER_ROW, values_only=True)
        header = [cell_text(v) for v in next(rows)]
        data = [[cell_text(v) for v in row] for row in rows]
    finally:
        wb.close()
    while data and not any(data[-1]):
        data.pop()
    return header, data


def compare_workbook(csv_path: Path = CSV_PATH, xlsx_path: Path = XLSX_PATH):
    """Return (ok, detail): the committed workbook must be the current dataset."""
    from build_final_workbook import prepare

    if not xlsx_path.exists():
        return False, f"{xlsx_path.name} is missing; run python build_final_workbook.py"
    expected, _raw, _dupes, _repeats = prepare(csv_path)
    header, actual = sheet_rows(xlsx_path)
    if header != HEADER:
        return False, f"{SHEET!r} header is {header}, expected {HEADER}"
    if len(actual) != len(expected):
        return False, (f"{SHEET!r} holds {len(actual):,} rows, the dataset produces "
                       f"{len(expected):,}; run python build_final_workbook.py")
    for i, (want, got) in enumerate(zip(expected, actual), 1):
        want, got = [words(v) for v in want], [words(v) for v in got]
        if want == got:
            continue
        column = next(HEADER[j] for j, (a, b) in enumerate(zip(want, got)) if a != b)
        j = HEADER.index(column)
        return False, (f"row {i} (question {want[1][:60]!r}) differs in {column!r}: "
                       f"workbook {got[j][:40]!r} vs dataset {want[j][:40]!r}; "
                       f"run python build_final_workbook.py")
    return True, f"{SHEET!r} matches all {len(expected):,} rows"


def compare_provenance(csv_path: Path = CSV_PATH, sidecar_path: Path = PROV_PATH):
    """Return (ok, detail): the sidecar must key exactly the current rows, in order."""
    from build_provenance import question_sha1

    if not sidecar_path.exists():
        return False, f"{sidecar_path.name} is missing; run python build_provenance.py"
    with open(sidecar_path, encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames != PROV_FIELDS:
            return False, (f"{sidecar_path.name} header is {reader.fieldnames}, expected "
                           f"{PROV_FIELDS}")
        sidecar = list(reader)
    with open(csv_path, encoding="utf-8-sig", newline="") as fh:
        dataset = list(csv.DictReader(fh))
    if len(sidecar) != len(dataset):
        return False, (f"{sidecar_path.name} holds {len(sidecar):,} rows, the dataset has "
                       f"{len(dataset):,}; run python build_provenance.py")
    for i, (record, row) in enumerate(zip(sidecar, dataset), 1):
        expected = question_sha1(row["question"])
        if record["question_sha1"] != expected:
            return False, (f"row {i} hashes {record['question_sha1'][:12]}, the dataset's "
                           f"question hashes {expected[:12]}; run python build_provenance.py")
    return True, f"{len(sidecar):,} row hashes match {sidecar_path.name}"


def compare_index(csv_path: Path = CSV_PATH, stamp_path: Path = STAMP_PATH):
    """Return (ok, detail): the recorded fingerprint must match the dataset."""
    from search_app import fingerprint

    if not stamp_path.exists():
        return False, (f"{stamp_path.name} is missing; rebuild the index "
                       f"(python search_app.py --rebuild) then run "
                       f"python check_freshness.py --record")
    recorded = stamp_path.read_text(encoding="utf-8").strip()
    actual = fingerprint(csv_path)
    if recorded != actual:
        return False, (f"index fingerprint {actual[:12]} does not match the recorded "
                       f"{recorded[:12]}: a question, subject or row-order edit invalidates "
                       f"the embedding cache, so run python search_app.py --rebuild then "
                       f"python check_freshness.py --record")
    return True, f"index fingerprint {actual[:12]} matches {stamp_path.name}"


def record(csv_path: Path = CSV_PATH, stamp_path: Path = STAMP_PATH) -> str:
    """Write the current fingerprint. Only valid once the cache has been rebuilt."""
    from search_app import fingerprint

    value = fingerprint(csv_path)
    stamp_path.write_text(value + "\n", encoding="utf-8")
    return value


def main() -> int:
    ap = argparse.ArgumentParser(description="Check committed artefacts against the dataset")
    ap.add_argument("--workbook", action="store_true", help="check final_dataset.xlsx only")
    ap.add_argument("--provenance", action="store_true",
                    help="check dataset_provenance.csv only")
    ap.add_argument("--index", action="store_true", help="check index_fingerprint.txt only")
    ap.add_argument("--record", action="store_true",
                    help="rewrite index_fingerprint.txt from the dataset (after a rebuild)")
    args = ap.parse_args()

    if args.record:
        import search_app

        value = record()
        _npy, meta_file = search_app.cache_paths()
        if meta_file.exists():
            cached = json.loads(meta_file.read_text(encoding="utf-8")).get("text_sha1")
            if cached != value:
                print(f"FATAL: {meta_file.name} holds {str(cached)[:12]}, so the cached "
                      f"index is stale; run python search_app.py --rebuild first")
                return 1
        print(f"recorded index fingerprint {value}")
        return 0

    every = not (args.workbook or args.index or args.provenance)
    selected = []
    if args.workbook or every:
        selected.append(("workbook", compare_workbook))
    if args.provenance or every:
        selected.append(("provenance", compare_provenance))
    if args.index or every:
        selected.append(("index", compare_index))

    failed = 0
    for name, check in selected:
        ok, detail = check()
        print(f"{name:<9}: {'PASS' if ok else 'FAIL'} - {detail}")
        failed += 0 if ok else 1
    print("VERDICT:", "PASS" if not failed else "FAIL")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
