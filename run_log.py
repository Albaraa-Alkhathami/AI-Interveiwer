"""Committed record of which run produced each generated question or answer.

`generation_runs.csv` holds one row per answer a generator accepted:

    question_sha1,script,model,timestamp,prompt_version,run_id

`regenerate_answers.py` and `generate_questions.py` append to it the moment a row is
accepted, and `build_provenance.py` reads it before any other source, so an answer from
a run is credited to that run with its model, time and prompt version instead of
`unknown`. The file is committed on purpose: a clone can reproduce the same sidecar, and
`check_freshness.py` never has to trust a file date.

Rows are keyed by the normalised question, the same key `dataset_provenance.csv` uses:

    key = lambda t: hashlib.sha1(" ".join(t.lower().split()).encode()).hexdigest()

A question answered twice appears twice. `load()` keeps the last record for a question,
because the last run is the one that produced the answer now in the dataset.

`prompt_version` is `<script>/<n>:<digest>`, where the digest fingerprints the actual
system and user prompt text. Editing a prompt changes the recorded version, so a run can
never silently claim a prompt it did not use; the leading number is bumped by hand when
the meaning of the prompt changes rather than its wording.
"""

from __future__ import annotations

import csv
import hashlib
import uuid
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent
DEFAULT_PATH = BASE / "generation_runs.csv"

# The origin `build_provenance.py` records for an answer named in this log.
ORIGIN = "run_log"
FIELDS = ["question_sha1", "script", "model", "timestamp", "prompt_version", "run_id"]


def normalise(text) -> str:
    return " ".join((text or "").lower().split())


def question_sha1(text: str) -> str:
    return hashlib.sha1(normalise(text).encode("utf-8")).hexdigest()


def digest(text: str) -> str:
    """Short fingerprint of a prompt, used to version it without a constant to maintain."""
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class RunLog:
    """Append-only writer; one row per accepted answer, flushed as it is written."""

    def __init__(self, path: Path | str | None = None, script: str = "",
                 model: str = "", prompt_version: str = ""):
        self.path = Path(path) if path else DEFAULT_PATH
        self.script = script
        self.model = model
        self.prompt_version = prompt_version
        self.run_id = uuid.uuid4().hex[:12]
        self._fh = None
        self._writer = None

    def __enter__(self) -> "RunLog":
        fresh = not (self.path.exists() and self.path.stat().st_size)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Appending rather than rewriting: a stopped run keeps every row it already
        # paid for, and the log stays a history rather than a snapshot.
        self._fh = open(self.path, "a", encoding="utf-8", newline="")
        self._writer = csv.DictWriter(self._fh, fieldnames=FIELDS)
        if fresh:
            self._writer.writeheader()
        return self

    def record(self, question: str, timestamp: str | None = None) -> dict:
        row = {
            "question_sha1": question_sha1(question),
            "script": self.script,
            "model": self.model,
            "timestamp": timestamp or utc_timestamp(),
            "prompt_version": self.prompt_version,
            "run_id": self.run_id,
        }
        self._writer.writerow(row)
        # Flushed per row: a run killed by the daily cap still leaves an accurate log.
        self._fh.flush()
        return row

    def __exit__(self, *exc) -> None:
        if self._fh:
            self._fh.close()


def load(path: Path | str | None = None) -> dict[str, dict]:
    """question_sha1 -> the latest record for it; empty when the log does not exist."""
    path = Path(path) if path else DEFAULT_PATH
    if not path.exists():
        return {}
    records: dict[str, dict] = {}
    with open(path, encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            key = (row.get("question_sha1") or "").strip()
            if key:
                records[key] = row
    return records
