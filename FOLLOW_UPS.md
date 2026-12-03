# Follow-ups — ranked work queue

Created 1 December 2026 from a review of the whole conversation and a read-only
measurement pass over the 23,513-row file. The ranking is by value to the
deliverable, not by what was already planned; the two known generation pools
(831 shared-answer rows, 789 boilerplate answers) stay top of the *execution*
queue but are not listed as ideas.

Status values: `queued`, `in progress`, `blocked on <x>`, `done`, `dropped`.

| # | Follow-up | Why it matters | Cost | Status |
|---:|---|---|---|---|
| 1 | Subject-label accuracy audit + relabel | `subject` is the brief's filter and the unit of the 138/138 coverage claim; a mislabeled row is unreachable for the reader who wants it | Local embeddings, no API spend; one index rebuild after relabels | done (38 rows; language-subject confusion still unaudited) |
| 2 | Answer-correctness sample (≈200 rows, rubric) | Every guard checks style and lexicon; nobody has measured whether the answers are *right* | 200 judged rows | queued |
| 3 | Question↔answer alignment scan | 831 shared answers are the visible wrong-question symptom; semantically unrelated pairs are the hidden version | Local embeddings, ~free | queued |
| 4 | Retrieval evaluation + "no confident match" state | The prototype's only value claim is unmeasured, and it always returns k answers even when nothing fits | 150–200 pooled queries | queued |
| 5 | CI: tests, audit, workbook freshness, index fingerprint | This session kept finding stale-workbook, stale-index and doc-drift bugs that a workflow catches on push | Hours, no tokens | queued |
| 6 | Provenance sidecar + data card + release assets | Rows carry no model, date, run or prompt version; the repo grew ~240 MB because a 60 MB CSV is committed per version | A sidecar CSV, a data card, a GitHub release | queued |
| 7 | Semantic duplication below the 0.98 star rule | `DATA_LIMITATIONS.md` admits it is not measured exhaustively; reviewers will ask how independent the samples are | Local embeddings + a written threshold policy | queued |
| 8 | Thin-subject decision: merge or generate | 6 subjects / 82 rows still carry the limited-data flag; blocks any "complete" claim | ~100 generated questions, or a relabel | blocked on the owner's choice |
| 9 | Restate or enforce the answer-length contract | Measured median 250 words, 58% above the documented 220-word target; every future rewrite pays ~2x the intended tokens | Doc edit, or a shorter target for new work | queued |
| 10 | Quota forecaster | Real numbers exist (48 requests for 41 small rows, ~215 answers/day); converts a pool size into days | Trivial | queued |
| 11 | Personal-data question cleanup | Measured at 28 rows (0.1%) — already nearly clean | Trivial | dropped (measurement says it is not a project) |

## Evidence behind the ranking (measured 1 December 2026)

- **Subject labels:** 18 questions naming Redux, RxJS or `connect` sit under
  *Behavioral & Career*. At least two more Vue questions carry no framework name
  and are filed under soft subjects anyway ("How do you use for directive with a
  range?" → Behavioral & Career; "How to use model directive with two way
  computed property?" → Machine Learning), so a keyword scan undercounts and the
  detector has to be embedding-based.
- **Length:** median 250 words, mean 232, and 13,645 rows (58.0%) exceed the
  220-word target in the style contract.
- **Personal-data questions:** 28 rows (0.1%), mostly Education and Personal
  Information. Too small to be a work item, so #11 is logged as dropped rather
  than deleted from the list.
- **Answer correctness:** no measurement exists at all — not small, absent.

## Log

### 1 Dec 2026 — queue created; item 1 started

Ranked the list above from the conversation history plus three read-only counts
(subject-label keyword hits, personal-data questions, answer-length
distribution). Nothing was changed in the dataset to produce it.

Item 1 in progress: built `audit_subject_labels.py`, a nearest-centroid check
over the existing question embeddings, to produce a reviewable mislabel list
without spending tokens.

### 1 Dec 2026 — item 1 done: subject-label audit + 38 relabels

At margin 0 the centroid check proposes 611 candidates (2.6%), but most are
defensible either way (a Java question that mentions BFS belongs to Java as much
as to Data Structures). The actionable subset is rows whose *soft* subject holds
plainly technical content: 39 rows, 37 of them in **Behavioral & Career**. All 39
were reviewed by hand and 38 relabelled through `subject_relabels.csv` and
`relabel_subjects.py`: Redux/RxJS/jQuery/babel/ES6 rows to JavaScript or React,
stack-heap and language-design rows to General Computer Science, queue and array
rows to Data Structures & Algorithms, the two Vue directive rows to Vue.js, plus
ArrayList, immutability, session-hijacking and board-game-AI cases. Three rows
were deliberately kept: two Education questions about data analytics in
teaching, and one behavioural question about explaining legacy code to a
non-technical manager.

Effect: soft-subject rows closer to a technical subject fell **39 → 3**, and the
three left are exactly the keeps. Behavioral & Career 599 → 562, JavaScript
332 → 340, React 246 → 252, General Computer Science 12 → 17 (still flagged).
Coverage held at 138/138, flagged rows 82 → 87, still six thin subjects. The
relabel changes the index fingerprint, so the index was rebuilt (23,513 x 384),
the workbook regenerated, the audit passed and 133 tests passed.

Known scope limit: this audit measures soft-vs-technical confusion only. Java vs
JavaScript vs C++ mix-ups are not measured and would need a second pass.

Next: item 2 (answer-correctness sample), which needs a rubric and ~200 judged
rows.
