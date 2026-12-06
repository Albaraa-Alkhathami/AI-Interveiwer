# Data card - Interview Questions Dataset

**File:** `combined_dataset.csv`
**Snapshot:** 23,490 rows, 46 subjects, 138/138 subject x difficulty cells, measured 5 December 2026
**Companion files:** `final_dataset.xlsx` (workbook), `dataset_provenance.csv` (per-row sidecar), `generation_runs.csv` (run log, section 2)
**Limitations in detail:** `DATA_LIMITATIONS.md` - read it before any use beyond practice
**Answer-correctness sample:** `CORRECTNESS_RUBRIC.md`

## 1. What this is

23,490 interview questions, each with one machine-written reference answer, labelled
`subject` and `difficulty`. It serves two purposes: practice material for interview
preparation, and the corpus behind the local semantic-search prototype (`search_app.py`).

It is **not** a factually verified knowledge base, a set of gold answers, or a source of
multiple acceptable answers per question.

| Property | Value |
|---|---:|
| Rows | 23,490 |
| Distinct question texts | 23,490 |
| Subjects | 46 |
| Easy / Medium / Hard | 8,497 / 7,857 / 7,136 |
| Subject x difficulty cells | 138 of 138 |
| Median answer length | 250 words (1,486 characters) |
| Rows flagged `limited data (<20 questions)` | 0 |

The median is above the current length target on purpose: new answers are written to 120–220
words, the bulk predates that target, and repaired rows are leaner than the ones they replace
(`DATA_LIMITATIONS.md` §1).

Schema (`combined_dataset.csv`, five required columns plus the flag):

| Column | Meaning |
|---|---|
| `prompt` | the task or scenario the question belongs to; often equals the question |
| `question` | the interview question, unique across the file |
| `answer` | one first-person reference answer, plain prose |
| `subject` | single primary subject label, exact-match filtered by the prototype |
| `difficulty` | `Easy` / `Medium` / `Hard`, inherited and unvalidated (see limitations §7) |
| `data_flag` | `limited data (<20 questions)` for the nine thin subjects, else empty |

Figures in sections 1, 2, 3, 4 and 6 were measured on the current 23,490-row file. Two come
from earlier measurements and say so where they appear: the 200-row correctness sample in
section 5, and the shared-answer-text counts, taken on the 23,954-row file before the last
dedupe. `DATA_LIMITATIONS.md` quotes the same 5 December measurements.

## 2. Where the rows came from

`dataset_provenance.csv` records, for every row, the committed file that holds the exact
question and the exact answer under that same question. Join it with:

```python
import csv, hashlib
key = lambda text: hashlib.sha1(" ".join(text.lower().split()).encode()).hexdigest()
sidecar = {r["question_sha1"]: r for r in csv.DictReader(open("dataset_provenance.csv", encoding="utf-8"))}
sidecar[key(question_text)]["question_origin"]
sidecar[key(question_text)]["answer_origin"]   # "run_log" -> the model, time and prompt
                                              # are in generation_runs.csv under that hash
```

### Questions - 23,098 of 23,490 trace to a committed file

| Origin | Rows | Share | File |
|---|---:|---:|---|
| `interview_forge_v3` | 20,433 | 87.2% | `datasets/interview_forge_v3_complete.csv` |
| `interviews_dataset_json` | 2,033 | 8.7% | `datasets/interviews_dataset.json` |
| `interview_questions` | 393 | 1.7% | `datasets/interview_questions.csv` |
| `huy_interview_dataset` | 136 | 0.6% | `datasets/huy_interview_dataset.csv` |
| `generated_questions` | 103 | 0.4% | `questions_generated_all.csv` (`openai/gpt-oss-20b`, `generate_questions.py`) |
| `software_questions` | 0 | 0.0% | `datasets/archive (1).zip!Software Questions.csv`; all 171 of its questions already appear in the corpora above |
| `unknown` | 392 | 1.7% | mostly data-science question texts; the PDF lists in `datasets/archive (2).zip` are their only candidate source, but that is inferred from subject and wording, not a measured text match, and the sidecar does not parse PDFs. Also holds the 15 questions rewritten by hand on 6 December 2026, which now match no source file |

### Answers - 476 of 23,490 trace to a committed file

| Origin | Rows | Share | File |
|---|---:|---:|---|
| `interview_questions` | 374 | 1.6% | `datasets/interview_questions.csv` |
| `generated_questions` | 35 | 0.1% | `questions_generated_all.csv` |
| `huy_interview_dataset` | 6 | 0.0% | `datasets/huy_interview_dataset.csv` |
| `answers_regenerated` | 2 | 0.0% | `answers_regenerated.csv` (rewrite batch review file) |
| `run_log` | 59 | 0.3% | `generation_runs.csv`, the committed per-row run log written on 5 December 2026 |
| `unknown` | 23,014 | 98.0% | no committed file holds this answer under this question |

**The gap is the point.** No run before 4 December 2026 wrote a model name, timestamp,
prompt version or run id per row, and the per-run review CSVs were scratch files (gitignored)
rather than records. That is now fixed for future runs: `regenerate_answers.py` and
`generate_questions.py` append one row per accepted answer to the committed
`generation_runs.csv` (`question_sha1, script, model, timestamp, prompt_version, run_id`), and
`build_provenance.py` credits those answers as `run_log`. The log is committed, so a clone
joins it to the sidecar on `question_sha1` and gets a model, a time and a prompt version.

The mechanism postdates the rows in this file. No shipped answer has a log entry, so the
sidecar still says `unknown` for 23,014 of them rather than guessing from file dates. The
only model evidence for those rows is in local run logs (`openai/gpt-oss-20b` for the 104
generated questions and the later rewrites) and in `DATA_LIMITATIONS.md` section 2.

`build_provenance.py --local-snapshots` adds the owner's two pre-clean copies, which are
not shipped, and writes `dataset_provenance.local.csv` (gitignored). With them, 21,906
answers (93.2%) trace to the pre-dedupe merge and 1,121 (4.8%) to the post-dedupe pre-clean
snapshot, leaving 49 unaccounted. That measures how far back the answers can be traced; it
still does not name a model or a date for any of them.

## 3. Collection process

The corpus was assembled from public-style question files, then extended and repaired:

1. The four corpora in section 2 were merged into a 28,770-row combined file.
2. 309 exact duplicate rows and 4,931 repeat copies of the same question were collapsed,
   keeping one answer per question (4,931 answer variants were discarded, limitations §4).
3. 11 questions were authored by hand to close the first coverage gaps.
4. 104 questions were generated by `openai/gpt-oss-20b` through `generate_questions.py`
   to close the remaining gaps, deduplicated against the corpus at cosine > 0.90.
5. 441 redundant questions were removed by `dedupe_answers.py` in reviewable passes, then a
   reviewed read of the whole 0.95-0.98 similarity band removed 82 more that were the same
   question as a row already kept, leaving 23,431 rows with every cell still covered, then 61 generated questions lifted the nine thin subjects to 20 and 2 of them were removed as same-question pairs, leaving 23,490.
6. 15 contact-form questions in Personal Information ("What is your full name?", "How can I
   email you?") were replaced by hand with interview questions and their answers rewritten on
   6 December 2026, without changing the row count; the review file is
   `personal_information_rewrites.csv`.

The 104 generated questions and the 26 authored ones (11 that closed coverage gaps, 15 that
replaced contact-form fields) are 0.6% of the file and are concentrated in the thin subjects, where they matter most (limitations §6).

No licence file accompanies the source corpora. **Redistribution terms are unresolved**;
treat the dataset as internal until that is settled.

## 4. Preprocessing, cleaning and labelling

| Pass | What it did | Evidence |
|---|---|---|
| Typography and chatter | normalised curly quotes, non-breaking hyphens and em dashes; removed assistant chatter and filler openers; no markdown or code fences | `clean_answers.py`; `audit_dataset.py` reports 0 for each |
| Defect rewrite | 50 defects repaired (4 chatbot persona leaks, 44 literal placeholders, 2 invented names); 52 answers accepted across four capped passes; a re-check on 6 December found and fixed 3 placeholders it had missed | `NEXT_SESSION.md`, item 12; `tests/test_dataset.py` |
| Answer length | no answer under 100 characters remains (minimum 106) | `audit_dataset.py` |
| Fabricated specifics | 0 metric or company-name inventions remain; a figure the question supplies is context, not invention | `audit_dataset.py` |
| Question dedupe | 523 rows removed: 441 by threshold passes, 82 confirmed by reading the 0.95-0.98 band; one representative kept per question | `dedupe_answers.py`, `semantic_duplicates_095.csv` |
| Subject labels | 167 rows relabelled across reviewed passes; on 6 December the 125 technical rows the lexical screen found under *Behavioral & Career* were read and moved, leaving 430 behavioural rows there | `relabel_subjects.py`, `behavioral_career_relabels.csv` |
| Persona | the six identity rows are policy questions and state no name: *Alex Petrov* is the intended convention, and no answer names the persona or any other person | item 12 log, 6 December re-check |

Difficulty was inherited from the sources and never re-checked against content
(limitations §7). Subject labels are single-label and were only partly audited
(limitations §5).

## 5. Uses

**Intended**
- Interview practice and question drill, with a reference answer to compare against.
- A semantic-search demo over a realistic-sized corpus (`search_app.py`).
- Style and format reference for generating further interview answers.

**Not intended, without extra work**
- Ground truth or fact-checking. A 200-row sample graded against `CORRECTNESS_RUBRIC.md`
  found 43.0% correct or generic, 32.5% strictly correct and **45.5% wrong**. Of the 91 wrong
  rows, 50 answer a different question, 40 are boilerplate and 1 is fabricated; only 5 of the
  200 make a false technical claim. The grades come from the same model family that wrote the
  answers and still need a human spot-check.
- Multiple acceptable answers per question: deduplication kept exactly one.
- Treating rows as independent samples without checking: no question pair remains at cosine
  0.98, and the 0.95-0.98 band was read in full - 82 confirmed duplicates removed, 56 rows that
  sit within 0.95 of a *different* question kept - with 1,852 rows within 0.90 (limitations §11).
- Per-subject benchmarking on the nine flagged subjects (9-19 questions each).
- Training a model to answer truthfully: 78.7% of answers contain no unique sentence, and
  963 rows share their answer text with another row, across 136 texts (827 surplus copies);
  see limitations §9 for the template counts.
- Treating the answers as stylistically diverse: 20,525 rows (87.4%) open with one of 14
  sentences shared with other answers, eight of which cover about 2,500 rows each. Accepted as a
  documented limitation rather than regenerated - 96 sessions of the free tier would replace 86%
  of the file - while the 296 rows whose whole answer repeats are queued for rewrite
  (limitations §9).

## 6. Distribution

| Artefact | Size | Purpose |
|---|---:|---|
| `combined_dataset.csv` | 60.6 MB | the dataset |
| `final_dataset.xlsx` | ~10 MB | formatted workbook: summary, per-subject, per-difficulty, coverage, all rows |
| `dataset_provenance.csv` | 1.6 MB | per-row sidecar (section 2) |
| `generation_runs.csv` | under 1 KB | per-row run log (section 2): model, timestamp, prompt version |
| `DATA_CARD.md`, `DATA_LIMITATIONS.md` | small | this card and the measured limits |

`make_release.py` bundles the CSV, workbook, sidecar, card and limitations into
`dist/dataset-<rows>-<sha8>.zip` with a `.sha256` beside it, and prints the
`gh release create` command. It never publishes: releasing is an explicit owner action.
Dataset versions belong in releases rather than commits, because each committed 60 MB CSV
adds about 27 MB packed to the repository.

CI (`.github/workflows/ci.yml`) runs the test suite, the dataset audit and
`check_freshness.py` on every push to `main`: the committed workbook, this sidecar's row
hashes and the recorded index fingerprint must all match the CSV.

## 7. Maintenance

After any dataset change:

1. `python -m pytest tests -q`
2. `python audit_dataset.py combined_dataset.csv`
3. `python build_final_workbook.py`
4. `python build_provenance.py`
5. `python check_freshness.py` (rebuild the index first and run
   `python check_freshness.py --record` if questions, subjects or row order changed)

**Provenance for new rows is automatic.** Both generators write the model, timestamp and
prompt version to `generation_runs.csv` as they accept each row, and `build_provenance.py`
reads it, so a run needs no extra step. The 23,014 answers already shipped stay `unknown`:
nothing recorded them at the time. The order above keeps the sidecar and the log in step
with the CSV.

## 8. Privacy and ethics

- **No human subjects.** The dataset contains interview questions and a fictional
  candidate's answers; no real person's data was collected.
- The persona (Alex Petrov), the employers, projects and academic record in the answers
  are invented but, as of 6 December 2026, internally consistent: one GPA (3.8) across
  seven Education rows, one award name across three rows with no conference or date, and
  one capstone project (item 15 in `FOLLOW_UPS.md`, edits in
  `education_persona_rewrites.csv`). Consistent fiction is still fiction.
- 12 rows (0.05%) still ask for personal details: eight Education rows about GPA, graduation
  year or school, and four scenario questions that ask for salary expectations. Their answers
  invent plausible details and are not real credentials. The 15 contact-form questions that
  used to sit in Personal Information ("What is your full name?", "How can I email you?")
  were rewritten on 6 December 2026 and no longer ask for contact details.
- Some questions name real companies as scenario context. No company data or endorsement
  is implied.
