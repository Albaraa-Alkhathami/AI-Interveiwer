# Delivery verification - 7 December 2026

The later [practical review](PRACTICAL_REVIEW.md) records additional UX/CI fixes,
new test totals and the current secure live-test handoff.

This is the current result. Earlier acceptance/recovery documents describe earlier
code and must not be interpreted as successful live Groq grading.

## Verdict

The application runs locally and its complete browser/API path works against an
explicitly labelled scripted test service. **Real AI analysis is blocked by HTTP
401 from Groq using the inherited environment credential.** No quota exhaustion
was observed, and no real-model correctness claim is made. A valid credential
entered locally and a final live three-answer acceptance run remain necessary.

## Observed browser journeys

| Journey | Observed result |
|---|---|
| Normal launcher | Started with the existing portable dependencies. Port 8765 was busy; another process was not stopped. App selected 8766. |
| Live service from UI | Selected Java, enabled assessment, started one question, submitted a technically sound differently worded answer about abstract classes/interfaces. The real provider returned HTTP 401. Answer remained saved; no grade was fabricated. External calls stopped. |
| Full scripted interview | On 8782, banner explicitly read `TEST ONLY · SCRIPTED FEEDBACK`. Selected Java, three questions, submitted correct/partial/wrong answers, saved each, navigated and finished. Three answer cards, rubric reasons/evidence, correct points, gaps, learning actions, aggregate strengths/weaknesses/review topics and calculation method appeared. Scripted scores were 100/50/0, average 50, coverage 3/3. This proves wiring, not grading accuracy. |
| Generated question/follow-up | Started another one-question interview using AI generation. A generated question appeared without a stored reference. Submitted answer mentioning `mutex to protect shared state`; an optional follow-up quoted exactly that phrase. Skipped it and finished; coverage 1/1, skipped 1. No recursive follow-up. All provider responses here were scripted. |
| Repeat dataset interview | A new Java interview showed three new, distinct questions: variables/scope/lifetime, ArrayList vs LinkedList, default interface methods. None matched the previous three (Lock/ReadWriteLock, CountDownLatch/Semaphore, wrapper classes). Completed without assessment; report honestly remained ungraded. |
| Search | UI query `Java inheritance`, subject Java, Easy returned five semantic results, beginning with `Explain the concept of inheritance in Java.` No grade came from similarity. |
| Latest production home | Normal `LOCAL WORKSPACE` banner, Java 227 available practice questions, System Design visibly disabled as `Under review`. |

The three-answer scripted service deliberately controls judgments; its stock
study text does not establish domain relevance or model quality. Production never
imports it and never switches to it when Groq fails. Real-provider recommendations
and concept discrimination still require live acceptance with valid access.

## Actual connections, traced through running code

| UI action | Actual path | AI/local role |
|---|---|---|
| Start interview | setup form -> `/api/practice` -> Handler.dispatch -> InterviewService.create -> QuestionSelector.select -> Adapter.rows | Reads original CSV; exact subject, full eligible pool, difficulty balancing, recent history, lexical/BGE duplicate guard. |
| Generate question | same practice request or Next -> `/api/question` -> prepare_question -> InterviewService.generate -> FeedbackService.complete -> provider `/chat/completions` | One generated question per current slot; validated relevance/duplication; explicit library fallback on failure. |
| Save/assess | answer form -> `/api/answer` -> save_answer -> analyze_answer -> evaluate -> FeedbackService.evaluate/complete/_request -> validate_assessment -> complete_answer | Answer saved before network. Actual correctness/reasoning/coverage from provider; no reference-word or embedding score. |
| Follow-up | validated `follow_up` -> complete_answer -> vocabulary/duplicate guards -> inserted next question | At most one; exact answer excerpt required; original context accompanies follow-up assessment. |
| Finish | finish button -> `/api/finish` -> InterviewService.finish -> results/evaluationView | No extra Groq call. Aggregates actual accepted assessments and renders each saved answer. |
| Retry | retry button -> `/api/retry-assessment` -> retry_assessment -> evaluate(retry=True) -> rebuild finished report | Same saved answer/reference, no additional question, no replay of successful grading, no bypass of daily STOP. |
| Search | library form -> `/api/search` -> Adapter.search -> imported search_app.search/confident -> local ONNX BGE | Semantic retrieval, not correctness scoring. |
| NLP | save_answer -> analyze_answer | Word/sentence counts and shared terms only. No grade. |
| Other corpus tools | Audit, alignment, generation, deduplication and retrieval-evaluation scripts | Offline maintenance, not called by interview routes. Empty `evaluation qustions.py` is not an evaluator. |

## Repairs added in this delivery pass

- Restored an ignored local portable runtime by reusing the installed dependencies;
  the worktree did not previously contain its runtime. No credential file was read.
- Core rubric/evidence/list/confidence validation still fails closed. Invalid
  **optional** improved answers or follow-ups are omitted with a notice, rather
  than discarding sound core assessment. Displayed generated study prose still
  must satisfy the existing style contract. Partial judgments now require gaps
  and learning actions; no fallback assessment is invented.
- Safe user-facing service messages replace environment variable names, raw HTTP
  diagnostics and validation internals. Console diagnostics retain safe error
  categories. The AI option starts enabled only when configured and the start
  button explicitly names the AI report; practice without assessment is labelled.
- Availability checking temporarily disables Start; live request status refreshes
  the UI's remaining allowance. Empty subject pools and impossible question counts
  are disabled rather than offering a broken start.
- Practice quarantine excludes reused references, recognizable nonanswers, unusable
  reference language and manually held sample rows. This is a selection sidecar,
  **not** a modification of the dataset or a claim that all other answers are right.

## Reference review

The eight prominent homepage specialties were sampled by available difficulty.
18 post-screen samples were technically spot-checked; four were held for review
(security-validation mismatch, incomplete sensitive-data scenario, generic
security decision answer, syntactically invalid Python snippet). Two earlier
explicit holds cover finalization guidance and invalid Iris indexing. Original
sample text and reasons are recorded in [reviewed_references.json](reviewed_references.json).
System Design's candidates were all caught by repeated/generic-reference screens;
it is unavailable rather than being populated with questionable questions.
This bounded review does **not** cover every answer in the 46-subject corpus.

The repeatable [audit tool](audit_practice_pool.py) exports
[pool counts and further review candidates](reports/practice-pool-review.json)
and an ignored `cache/reference-quarantine.csv` containing per-question SHA-1,
subject/difficulty, original question and exclusion reasons. No question/reference
pair is re-associated with another row. The same-row invariant is tested.

| Featured subject | Eligible after screen | Easy / Medium / Hard |
|---|---:|---|
| Java | 227 | 125 / 102 / 0 |
| Python | 17 | 0 / 8 / 9 |
| JavaScript | 12 | 11 / 1 / 0 |
| SQL & Databases | 10 | 3 / 4 / 3 |
| Machine Learning | 77 | 21 / 30 / 26 |
| Cybersecurity | 894 | 288 / 287 / 319 |
| System Design | 0 | Under review |
| Data Science | 41 | 11 / 16 / 14 |

Total quarantined: **10,324 of 23,490 rows**. Question selection uses remaining
available difficulty levels, never adds duplicates to fill a plan. Java Hard is
unavailable after withholding its generic references. That is preferable to
pretending those references answer the questions.

## Tests and limitations

- New failures were demonstrated before fixes: generic reference still selected,
  optional study material discarding valid analysis, and partial judgments with
  no learning actions being accepted.
- Latest full suite: **338 passed, 2 skipped**. Root CLI-query tests require the
  separate ignored root index; local adapter ONNX tests ran successfully.
- Ready local BGE, 12 Java interviews of five questions: **12 different sequences,
  57 distinct questions, zero repeats within a session**. See
  [measured selection evidence](reports/delivery-selection.json).
- Audit: no blockers, 23,490 rows, 138/138 cells. Cleaner: zero typography changes,
  three pre-existing dry-run suggestions, nothing applied. Freshness: workbook,
  provenance and fingerprint PASS. Python syntax and diff whitespace checks PASS.
- Launcher was exercised from a different working directory using its absolute
  script path; it served the current worktree successfully. A genuinely new
  colleague's machine and cold network installation were **not** available for
  testing. Setup still needs Internet for its pinned public dependencies/models.
- One sandboxed UI connection attempt could not reach the provider. The authorized
  unsandboxed UI request then reached Groq and returned 401; there were no automatic
  retries, provider/model fallback, billing changes, or keys in files/chat output.

## Run on a colleague's Windows device

From the repository root in PowerShell, install once:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\local_interviewer\setup.ps1
```

For assessed interviews, enter a valid Groq credential at the masked terminal
prompt (never in chat, source code or a file):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\local_interviewer\start-groq.ps1 -MaxRequests 12
```

Open **the URL printed by the launcher**, not a fixed port or Go Live. The launcher
does not replace existing listeners. Keep the terminal open; Ctrl+C stops your
server. Use `-DatasetOnly` for honest ungraded practice. The current local normal
server is running at http://127.0.0.1:8766 with assessment disabled. No changes
were pushed, and the shared original checkout was not edited.

Offline verification with the portable runtime:

```powershell
.\local_interviewer\runtime\python\python.exe -B -m pytest tests local_interviewer/tests -q
.\local_interviewer\runtime\python\python.exe -B .\local_interviewer\check.py audit
.\local_interviewer\runtime\python\python.exe -B .\local_interviewer\check.py clean
.\local_interviewer\runtime\python\python.exe -B .\local_interviewer\check.py freshness
```

Do not present the scripted provider as live AI. Before calling the demo ready,
repeat the assessed three-answer browser journey using valid Groq access and
review its actual technical explanations and recommendations.
