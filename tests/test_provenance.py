"""The provenance sidecar: first-match precedence and per-question answer matching."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

import build_provenance as bp  # noqa: E402


def write_csv(path: Path, header: list[str], rows: list[list[str]]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def dataset(*specs) -> list[dict]:
    return [{"question": q, "answer": a, "subject": "Java", "difficulty": "Easy",
             "prompt": "", "data_flag": ""} for q, a in specs]


def test_question_and_answer_credit_their_source(tmp_path):
    corpus = tmp_path / "corpus.csv"
    write_csv(corpus, ["question", "answer"],
              [["What is a monitor?", "A monitor guards shared state."]])
    source = bp.Source("corpus", str(corpus), "question", "answer")
    rows = bp.build(dataset(("What is a monitor?", "A monitor guards shared state.")),
                    [source], [source])
    assert rows[0]["question_origin"] == "corpus"
    assert rows[0]["answer_origin"] == "corpus"


def test_answer_under_a_different_question_is_not_credited(tmp_path):
    """Same sentence, different question: that is not evidence this row came from there."""
    corpus = tmp_path / "corpus.csv"
    write_csv(corpus, ["question", "answer"],
              [["What is a semaphore?", "A monitor guards shared state."]])
    source = bp.Source("corpus", str(corpus), "question", "answer")
    rows = bp.build(dataset(("What is a monitor?", "A monitor guards shared state.")),
                    [source], [source])
    assert rows[0]["answer_origin"] == "unknown"


def test_first_source_wins_and_generated_is_last(tmp_path):
    corpus = tmp_path / "corpus.csv"
    generated = tmp_path / "generated.csv"
    write_csv(corpus, ["question", "answer"], [["Shared question?", "corpus answer"]])
    write_csv(generated, ["question", "answer"], [["Shared question?", "generated answer"]])
    sources = [bp.Source("corpus", str(corpus), "question", "answer"),
               bp.Source("generated", str(generated), "question", "answer")]
    rows = bp.build(dataset(("Shared question?", "generated answer")), sources, sources)
    assert rows[0]["question_origin"] == "corpus", "precedence must follow the list order"
    assert rows[0]["answer_origin"] == "generated"


def test_rewrite_batch_credits_the_new_answer(tmp_path):
    run = tmp_path / "run.csv"
    write_csv(run, ["question", "new_answer"], [["What is a monitor?", "Rewritten answer."]])
    source = bp.Source("answers_run", str(run), "question", "new_answer")
    rows = bp.build(dataset(("What is a monitor?", "Rewritten answer.")), [], [source])
    assert rows[0]["answer_origin"] == "answers_run"


def test_unknown_when_nothing_matches(tmp_path):
    corpus = tmp_path / "corpus.csv"
    write_csv(corpus, ["question", "answer"], [["Something else?", "Other."]])
    source = bp.Source("corpus", str(corpus), "question", "answer")
    rows = bp.build(dataset(("What is a monitor?", "An answer.")), [source], [source])
    assert rows[0]["question_origin"] == "unknown"
    assert rows[0]["answer_origin"] == "unknown"


def test_question_hash_ignores_case_and_spacing():
    assert bp.question_sha1("What  is a MONITOR?") == bp.question_sha1("what is a monitor?")
    assert bp.question_sha1("What is a monitor?") != bp.question_sha1("What is a semaphore?")


def test_run_log_credits_the_answer_that_no_other_file_holds(tmp_path):
    """A run log entry names the model and date, so it outranks the text match."""
    run = tmp_path / "generation_runs.csv"
    write_csv(run, ["question_sha1", "script", "model", "timestamp", "prompt_version",
                    "run_id"],
              [[bp.question_sha1("What is a monitor?"), "regenerate_answers",
                "openai/gpt-oss-20b", "2026-12-04T10:00:00Z", "v1", "abc123"] ])
    rows = bp.build(dataset(("What is a monitor?", "An answer no file holds.")), [], [],
                    run_records=__import__("run_log").load(run))
    assert rows[0]["answer_origin"] == "run_log"
    assert rows[0]["question_origin"] == "unknown", "a rewrite run did not write the question"


def test_run_log_entry_for_another_question_is_not_credited(tmp_path):
    rows = bp.build(dataset(("What is a monitor?", "An answer.")), [], [],
                    run_records={bp.question_sha1("What is a semaphore?"): {"model": "m"}})
    assert rows[0]["answer_origin"] == "unknown"
