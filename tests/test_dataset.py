"""Regression tests for the dataset and the offline cleaner.

Fast by design: the dataset/cleaner tests read the CSV directly, and the two
filter tests drive the CLI once each so the exact-match guarantee is checked
end to end rather than through a copy of the logic.

    python -m pytest tests -q
"""

from __future__ import annotations

import csv
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
CSV_PATH = BASE / "combined_dataset.csv"
sys.path.insert(0, str(BASE))

from clean_answers import clean, normalise_typography, safe  # noqa: E402

REQUIRED_COLUMNS = ["prompt", "question", "answer", "subject", "difficulty"]

# The model lives in the gitignored embeddings/ cache, so a clean clone - and CI -
# cannot run the two end-to-end CLI queries that search the real index.
INDEX_READY = (BASE / "embeddings" / "model" / "model.onnx").exists()
requires_index = pytest.mark.skipif(
    not INDEX_READY,
    reason="needs embeddings/model; build it with python search_app.py --rebuild",
)


@pytest.fixture(scope="module")
def rows() -> list[dict]:
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def test_schema_has_exact_required_columns(rows):
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        columns = next(csv.reader(f))
    assert columns[:5] == REQUIRED_COLUMNS


def test_no_empty_required_fields(rows):
    for column in ["question", "answer", "subject", "difficulty"]:
        empty = [i for i, r in enumerate(rows) if not r[column].strip()]
        assert not empty, f"{column} empty in {len(empty)} rows, first at {empty[:3]}"


def test_question_texts_are_unique(rows):
    counts = Counter(" ".join(r["question"].lower().split()) for r in rows)
    duplicates = {q: n for q, n in counts.items() if n > 1}
    assert not duplicates, f"{len(duplicates)} duplicate questions, e.g. {list(duplicates)[:2]}"


GPA_CLAIM = re.compile(
    r"(?:\b(?P<slash>\d\.\d{1,2})\s*/\s*4\.0"
    r"|\b(?P<before>\d\.\d{1,2})\s+GPA\b"
    r"|\bGPA\s+(?:of|at)\s+(?P<after>\d\.\d{1,2})"
    r"|\bGPA\s+(?:stands|sits)\s+at\s+(?P<verb>\d\.\d{1,2})"
    r"|\bGPA\s+(?:above|over|near)\s+(?P<above>\d\.\d{1,2}))",
    re.I,
)


# An answer must speak as the candidate. These are the openers that mean the text is
# instructing the reader instead: item 16 found six such answers ("Start by measuring
# where time is actually lost", "Answer with concrete scope: the problem studied").
# "You should hire me because..." is deliberately not matched - it answers its question.
ADVICE_OPENER = re.compile(
    r"(?i)^(?:answer\b|start\b|begin\b|focus\b|consider\b|avoid\b|remember\b|"
    r"make\s+sure\b|keep\s+in\s+mind\b)"
)


def test_no_answer_opens_with_instruction_to_the_reader(rows):
    """A new answer must not open by telling the reader what to do.

    The voice contract is first person ("I start by..."). Six answers broke it by
    opening with an imperative; the phrase list that found the first five missed them
    because it searched whole sentences rather than the first word. Checking the opener
    is the cheap generalisation, and it cannot drift with the wording of the rest.
    """
    offenders = [r["question"] for r in rows if ADVICE_OPENER.match(r["answer"].strip())]
    assert not offenders, (
        f"{len(offenders)} answers open by instructing the reader, e.g. {offenders[:3]}"
    )


def test_persona_states_one_gpa(rows):
    """Item 15's choice of 3.8 must survive later rewrites of the same answers.

    Seven Education answers state a GPA, and before item 15 they stated five different
    numbers, so a reviewer comparing two answers met two candidates. The guard reads only
    the figures a sentence ties to "GPA" or to the 4.0 scale: the course scores a standing
    answer quotes (4.0 in foundational subjects, 3.9 in a capstone) are per-course marks
    and are deliberately not matched.
    """
    claims = Counter()
    for row in rows:
        for match in GPA_CLAIM.finditer(row["answer"]):
            claims[match.group(match.lastgroup)] += 1
    assert claims, "no GPA claim found; the guard has lost its target"
    assert set(claims) == {"3.8"}, (
        f"the persona states {len(claims)} different GPAs: {dict(claims)} - item 15 fixed "
        "this to 3.8, so a rewrite that states another value is the same defect returning"
    )


def test_no_answer_keeps_the_broken_article_placeholder(rows):
    """The `an` -> `n` template defect item 12 repaired must not come back.

    "With n improved system on the line" is the same placeholder that took four repair
    passes on 1 December. Three rows reintroduced it after that pass, so it is pinned here
    rather than left to a scan nobody runs. The pattern is anchored to a sentence start on
    purpose: "a network with n hidden layers" is a variable, not a dropped article.
    """
    pattern = re.compile(r"(?i)(?:^|\.\s+)(?:with|owned) n\s+[a-z]")
    offenders = [r["question"] for r in rows if pattern.search(r["answer"])]
    assert not offenders, (
        f"{len(offenders)} answers keep the placeholder 'n' instead of 'an', "
        f"e.g. {offenders[:3]}"
    )


def test_difficulty_values_are_the_three_levels(rows):
    assert {r["difficulty"] for r in rows} == {"Easy", "Medium", "Hard"}


def test_every_subject_covers_all_three_levels(rows):
    present = {(r["subject"], r["difficulty"]) for r in rows}
    subjects = {r["subject"] for r in rows}
    missing = [(s, d) for s in subjects for d in ("Easy", "Medium", "Hard") if (s, d) not in present]
    assert not missing, f"uncovered cells: {missing}"


@requires_index
def test_subject_filter_is_exact_and_excludes_the_other_subject():
    """`-s Java` must never surface JavaScript rows (the bug the exact match fixed)."""
    out = subprocess.run(
        [sys.executable, "search_app.py", "-q", "closures and the event loop", "-s", "Java", "-k", "5"],
        cwd=BASE, capture_output=True, text=True, timeout=300,
    )
    assert out.returncode == 0, out.stderr[-800:]
    assert "JavaScript" not in out.stdout, "substring match leaked JavaScript into a Java query"


def test_unknown_subject_exits_with_suggestion():
    out = subprocess.run(
        [sys.executable, "search_app.py", "-q", "anything", "-s", "jav"],
        cwd=BASE, capture_output=True, text=True, timeout=300,
    )
    assert out.returncode != 0
    assert "did you mean" in (out.stdout + out.stderr).lower()


def test_unknown_difficulty_is_rejected():
    out = subprocess.run(
        [sys.executable, "search_app.py", "-q", "anything", "-d", "Impossible"],
        cwd=BASE, capture_output=True, text=True, timeout=300,
    )
    assert out.returncode != 0, "an invalid difficulty must fail, not silently return nothing"


def test_rebuild_alone_finishes_without_loading_the_embedder(monkeypatch):
    """`--rebuild` rebuilt the index and then exited 2 asking for a query."""
    import search_app as sa

    monkeypatch.setattr(sa, "load_dataset", lambda: ([], {}))
    monkeypatch.setattr(sa, "print_report", lambda report: None)
    monkeypatch.setattr(sa, "build_index", lambda rows, rebuild=False: None)

    def refuse(self):
        raise AssertionError("--rebuild alone must not load the embedder")

    monkeypatch.setattr(sa.Embedder, "__init__", refuse)
    monkeypatch.setattr(sys, "argv", ["search_app.py", "--rebuild"])
    sa.main()  # a SystemExit here is the bug this pins


@requires_index
def test_difficulty_filter_returns_only_that_level():
    out = subprocess.run(
        [sys.executable, "search_app.py", "-q", "memory management and pointers", "-d", "Hard", "-k", "5"],
        cwd=BASE, capture_output=True, text=True, timeout=300,
    )
    assert out.returncode == 0, out.stderr[-800:]
    levels = [ln.split("·")[1].strip() for ln in out.stdout.splitlines() if "·" in ln]
    assert levels, "expected at least one result"
    assert set(levels) == {"Hard"}, f"difficulty filter leaked other levels: {set(levels)}"


class TestIndexFingerprint:
    """Answer edits must not invalidate the index; question edits must."""

    HEADER = ["prompt", "question", "answer", "subject", "difficulty", "data_flag"]

    def _write(self, path, question: str, answer: str) -> None:
        with open(path, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=self.HEADER)
            w.writeheader()
            w.writerow({"prompt": "p", "question": question, "answer": answer,
                        "subject": "Java", "difficulty": "Easy", "data_flag": ""})

    def test_answer_change_keeps_the_fingerprint(self, tmp_path):
        import search_app as sa

        a, b = tmp_path / "a.csv", tmp_path / "b.csv"
        self._write(a, "What is a monitor?", "short answer")
        self._write(b, "What is a monitor?", "a completely different and much longer answer")
        assert sa.fingerprint(a) == sa.fingerprint(b)

    def test_question_change_invalidates_the_fingerprint(self, tmp_path):
        import search_app as sa

        a, b = tmp_path / "a.csv", tmp_path / "b.csv"
        self._write(a, "What is a monitor?", "same answer")
        self._write(b, "What is a semaphore?", "same answer")
        assert sa.fingerprint(a) != sa.fingerprint(b)

    def test_row_order_invalidates_the_fingerprint(self, tmp_path):
        import search_app as sa

        header = self.HEADER
        a, b = tmp_path / "a.csv", tmp_path / "b.csv"
        for path, order in ((a, [0, 1]), (b, [1, 0])):
            rows = [
                {"prompt": "p", "question": "Q1?", "answer": "a", "subject": "Java",
                 "difficulty": "Easy", "data_flag": ""},
                {"prompt": "p", "question": "Q2?", "answer": "a", "subject": "Java",
                 "difficulty": "Easy", "data_flag": ""},
            ]
            with open(path, "w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=header)
                w.writeheader()
                for i in order:
                    w.writerow(rows[i])
        assert sa.fingerprint(a) != sa.fingerprint(b), (
            "reordering rows must rebuild: the .npy rows would otherwise misalign"
        )


class TestCleaner:
    def test_removes_trailing_chatter(self):
        answer = (
            "A supervisor restarts failed children according to the restart policy. "
            "Feel free to ask if you have more questions about this."
        )
        cleaned = clean(answer)
        assert "Feel free" not in cleaned
        assert cleaned.endswith("policy.")
        assert safe(answer, cleaned)[0]

    def test_strips_leading_filler_and_capitalises(self):
        assert clean("Certainly. A mutex guards shared state.").startswith("A mutex")

    def test_unwraps_bold_but_never_code(self):
        assert clean("At the top sits the **root injector**, created at boot.") == (
            "At the top sits the root injector, created at boot."
        )
        exponent = "def sq(x): return x ** 2"
        assert clean(exponent) == exponent, "python exponent operator must survive"
        glob = "Add a route with the path '**' as the last entry."
        assert clean(glob) == glob, "glob pattern must survive"

    def test_normalises_typographic_punctuation(self):
        assert normalise_typography("It\u2019s a \u201cclassic\u201d trade\u2011off \u2014 really.") == (
            'It\'s a "classic" trade-off - really.'
        )

    def test_normalisation_leaves_ellipsis_and_ascii_alone(self):
        assert normalise_typography("Plain text, no change\u2026") == "Plain text, no change\u2026"

    def test_typography_is_independent_of_the_length_guard(self):
        """Short rows must still be normalised; the guard only protects chatter removal."""
        short = "It\u2019s short."
        assert safe(short, clean(short))[0] is False  # guard skips it
        assert normalise_typography(short) == "It's short."  # yet it is still fixed

    def test_collapses_double_spaces_in_prose(self):
        assert clean("A mutex  guards shared   state.") == "A mutex guards shared state."

    def test_keeps_code_indentation(self):
        code = "def f():\n    x = 1\n    return  x"
        assert clean(code) == code, "indentation must survive"

    def test_guard_rejects_answers_that_become_too_thin(self):
        answer = "Yes. Feel free to ask if you have more questions about this."
        ok, why = safe(answer, clean(answer))
        assert not ok and why == "too short after cleaning"


class TestNoConfidentMatch:
    """A query the corpus cannot answer must not be dressed up as an answer."""

    def _row(self, score):
        return {"question": "q", "answer": "a", "subject": "Python",
                "difficulty": "Easy", "prompt": "p", "score": score}

    def test_confident_helper(self):
        import search_app as sa

        assert sa.confident([self._row(0.61)], 0.60)
        assert not sa.confident([self._row(0.59)], 0.60)
        assert not sa.confident([], 0.60)

    def test_flags_a_weak_best_score(self, capsys):
        import search_app as sa

        sa.show("how do I cook rice", [self._row(0.42)], min_score=0.60)
        out = capsys.readouterr().out
        assert "no confident match" in out.lower()
        assert "0.420" in out
        assert "Q: q" in out, "the closest rows are still shown, just labelled"

    def test_silent_when_the_best_score_clears_the_threshold(self, capsys):
        import search_app as sa

        sa.show("how do I cook rice", [self._row(0.81)], min_score=0.60)
        assert "no confident match" not in capsys.readouterr().out.lower()

    def test_zero_threshold_keeps_the_old_behaviour(self, capsys):
        import search_app as sa

        sa.show("how do I cook rice", [self._row(0.10)], min_score=0.0)
        assert "no confident match" not in capsys.readouterr().out.lower()
