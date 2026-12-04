"""The freshness gate CI runs: a stale workbook or index stamp must fail it."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import openpyxl

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

import build_provenance as bp  # noqa: E402
import check_freshness as cf  # noqa: E402
from build_final_workbook import prepare  # noqa: E402

HEADER = ["prompt", "question", "answer", "subject", "difficulty", "data_flag"]
GOOD = (
    "I keep the failure isolated by wrapping the write in a retry with an idempotency key, "
    "so a duplicate delivery cannot apply the change twice. When the queue backs up I shed "
    "load at the edge instead of letting the consumer fall further behind."
)
ROWS = [
    ["cv", "How do you bound a queue?", GOOD, "DevOps", "Hard", ""],
    ["cv", "How do you isolate a failure?", GOOD + " Each hop retries once.", "DevOps", "Medium", ""],
]


def write_csv(path: Path) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        w.writerows(ROWS)


def write_xlsx(path: Path, rows) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = cf.SHEET
    ws.append(["title"])
    ws.append(["subtitle"])
    ws.append([])
    ws.append(cf.HEADER)
    for row in rows:
        ws.append(list(row))
    wb.save(path)


def test_matching_workbook_passes(tmp_path):
    csv_path, xlsx_path = tmp_path / "data.csv", tmp_path / "book.xlsx"
    write_csv(csv_path)
    expected, *_ = prepare(csv_path)
    write_xlsx(xlsx_path, expected)
    ok, detail = cf.compare_workbook(csv_path, xlsx_path)
    assert ok, detail


def test_edited_answer_fails(tmp_path):
    csv_path, xlsx_path = tmp_path / "data.csv", tmp_path / "book.xlsx"
    write_csv(csv_path)
    expected, *_ = prepare(csv_path)
    expected[1][2] = expected[1][2] + " An extra sentence nobody rebuilt the workbook for."
    write_xlsx(xlsx_path, expected)
    ok, detail = cf.compare_workbook(csv_path, xlsx_path)
    assert not ok
    assert "answer" in detail and "build_final_workbook" in detail


def test_line_endings_do_not_count_as_staleness(tmp_path):
    """git archive on Windows writes CRLF; the same words must not fail the gate."""
    csv_path, xlsx_path = tmp_path / "data.csv", tmp_path / "book.xlsx"
    write_csv(csv_path)
    expected, *_ = prepare(csv_path)
    expected[0][2] = expected[0][2].replace(" ", "\r\n")
    write_xlsx(xlsx_path, expected)
    ok, detail = cf.compare_workbook(csv_path, xlsx_path)
    assert ok, detail


def test_missing_row_fails(tmp_path):
    csv_path, xlsx_path = tmp_path / "data.csv", tmp_path / "book.xlsx"
    write_csv(csv_path)
    expected, *_ = prepare(csv_path)
    write_xlsx(xlsx_path, expected[:-1])
    ok, detail = cf.compare_workbook(csv_path, xlsx_path)
    assert not ok
    assert "holds 1 rows, the dataset produces 2" in detail


def test_provenance_sidecar_must_key_the_current_rows(tmp_path):
    csv_path, sidecar = tmp_path / "data.csv", tmp_path / "prov.csv"
    write_csv(csv_path)
    with open(csv_path, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    bp.write_sidecar(sidecar, bp.build(rows, [], []))
    assert cf.compare_provenance(csv_path, sidecar)[0]

    records = bp.build(rows, [], [])
    records[0]["question_sha1"] = "0" * 40
    bp.write_sidecar(sidecar, records)
    ok, detail = cf.compare_provenance(csv_path, sidecar)
    assert not ok
    assert "build_provenance" in detail


def test_index_stamp_must_match_the_dataset(tmp_path):
    csv_path, stamp = tmp_path / "data.csv", tmp_path / "stamp.txt"
    write_csv(csv_path)
    stamp.write_text("0" * 40 + "\n", encoding="utf-8")
    ok, detail = cf.compare_index(csv_path, stamp)
    assert not ok and "rebuild" in detail
    cf.record(csv_path, stamp)
    assert cf.compare_index(csv_path, stamp)[0]
