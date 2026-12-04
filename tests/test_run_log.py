"""The committed run log: columns, append behaviour and last-run-wins."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

import run_log  # noqa: E402


def read_rows(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def test_writes_the_columns_build_provenance_reads(tmp_path):
    """The log row is what turns an `unknown` answer into a model, a date and a prompt."""
    path = tmp_path / "generation_runs.csv"
    with run_log.RunLog(path, "regenerate_answers", "openai/gpt-oss-20b",
                        "regenerate_answers/1:abc12345") as log:
        log.record("What is a monitor?", timestamp="2026-12-04T10:00:00Z")

    rows = read_rows(path)
    assert len(rows) == 1
    assert list(rows[0]) == run_log.FIELDS, "column set is part of the contract"
    assert rows[0]["question_sha1"] == run_log.question_sha1("What is a monitor?")
    assert rows[0]["script"] == "regenerate_answers"
    assert rows[0]["model"] == "openai/gpt-oss-20b"
    assert rows[0]["timestamp"] == "2026-12-04T10:00:00Z"
    assert rows[0]["prompt_version"] == "regenerate_answers/1:abc12345"
    assert len(rows[0]["run_id"]) == 12


def test_default_timestamp_is_utc(tmp_path):
    path = tmp_path / "generation_runs.csv"
    with run_log.RunLog(path, "generate_questions", "m", "generate_questions/1:abc") as log:
        row = log.record("A question?")
    assert row["timestamp"].endswith("Z")
    assert len(row["timestamp"]) == 20, row["timestamp"]


def test_append_keeps_one_header_and_both_runs(tmp_path):
    path = tmp_path / "generation_runs.csv"
    with run_log.RunLog(path, "regenerate_answers", "m", "v1") as log:
        log.record("First question?")
    with run_log.RunLog(path, "regenerate_answers", "m", "v1") as log:
        log.record("Second question?")

    rows = read_rows(path)
    assert len(rows) == 2, "a second run must append, not rewrite"
    assert [r["question_sha1"] for r in rows] == [
        run_log.question_sha1("First question?"),
        run_log.question_sha1("Second question?"),
    ]


def test_later_run_wins_for_the_same_question(tmp_path):
    """The last run is the one that produced the answer now in the dataset."""
    path = tmp_path / "generation_runs.csv"
    key = run_log.question_sha1("What is a monitor?")
    with run_log.RunLog(path, "regenerate_answers", "old-model", "v1") as log:
        log.record("What is a monitor?", timestamp="2026-12-01T00:00:00Z")
    with run_log.RunLog(path, "regenerate_answers", "new-model", "v2") as log:
        log.record("What is a monitor?", timestamp="2026-12-04T00:00:00Z")

    records = run_log.load(path)
    assert set(records) == {key}
    assert records[key]["model"] == "new-model"
    assert records[key]["timestamp"] == "2026-12-04T00:00:00Z"


def test_missing_log_loads_empty(tmp_path):
    assert run_log.load(tmp_path / "absent.csv") == {}


def test_prompt_version_changes_when_the_prompt_does():
    """A prompt edit must change the version, not reuse the old label."""
    import regenerate_answers as ra

    original = ra.prompt_version()
    assert original.startswith("regenerate_answers/1:")
    assert run_log.digest(ra.SYSTEM + ra.USER_TMPL) in original
    assert run_log.digest(ra.SYSTEM + ra.USER_TMPL + " stricter") != \
        run_log.digest(ra.SYSTEM + ra.USER_TMPL)
