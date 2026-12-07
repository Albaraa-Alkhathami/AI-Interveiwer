# Practical pre-delivery review

Latest review of the existing JavaScript/Python architecture. Earlier repairs and
measurements remain in [DELIVERY_VERIFICATION.md](DELIVERY_VERIFICATION.md).
Existing local changes were preserved; no dataset changes, colleague-file
deletions, architectural replacement or GitHub upload occurred.

## 1. Findings, ordered by delivery impact

| Priority | Finding | Evidence / disposition |
|---|---|---|
| Blocker | Real Groq acceptance is still incomplete. | The previous UI assessment reached Groq and returned HTTP 401: authorization failure, not daily quota. This pass did not resend that inherited credential. The masked local launcher was supplied; no live server appeared on requested port 8785 during this review. |
| High | Configuration was advertised as service availability. | Changed the message to say configured, with connection checked on submission. Configuration alone is not authentication or quota evidence. |
| High | Different assessment failures had one vague explanation. | New tests reproduced missing connection/incomplete/unverified-response reasons and stale transient errors after success. Repaired without exposing raw provider bodies or environment details. |
| High | Website tests were outside CI. | Workflow ran only the root tests. It now runs both offline suites. |
| Medium | Long technical text broke phone report layout. | Controlled long-identifier card at viewport 390 produced scroll width 4606 before repair, 375 after wrapping repair. |
| Medium | Test marker depended on responsive navigation. | Added a dedicated banner outside that navigation: scripted feedback is explicitly not real AI assessment. Verified visible in narrow report layout. |
| Medium | Startup help assumed port 8765. | Launcher may choose another free port. Help now uses the printed address and masked assessed-interview launcher. |
| Quality debt | Some references are repeated, generic or mismatched. | Existing bounded review/quarantine inspected and retained. Passing the screen does not certify all remaining answers. |

### Actual code-to-interface map

| Stage | Actual implementation | Connected? |
|---|---|---|
| Open | [app.js](web/app.js) `boot` -> GET `/api/bootstrap` -> [server.py](backend/server.py) `Handler.do_GET` | Yes: restores run/report, subjects, CSRF and AI configuration status. |
| Read corpus | [adapter.py](backend/adapter.py) `Adapter.__init__` imports [search_app.py](../search_app.py), calls `load_dataset` | Yes: original CSV reader, no invented question/reference pairing. |
| Start/select | `configure` -> `/api/practice` -> `Handler.dispatch` -> [interview.py](backend/interview.py) `InterviewService.create` -> [questions.py](backend/questions.py) `QuestionSelector.select` | Yes: whole eligible exact-subject pool, available difficulty balance, random order, recent-ID preference, lexical/BGE duplicate guard. |
| Reference hold | `Adapter.__init__` -> [reference_quality.py](backend/reference_quality.py) `screen_references` -> selector excludes held IDs | Yes: generic/reused/non-English references and [manual holds](reviewed_references.json); original CSV unchanged. |
| Generate | Practice/Next -> `/api/question` -> `prepare_question` -> `generate` -> [feedback.py](backend/feedback.py) `FeedbackService.complete` | Connected if requested; valid generated question has no stored reference. Invalid generation visibly falls back to the library. |
| Save | `room` form -> `/api/answer` -> `submit_answer` -> `save_answer` | Yes: saves original answer and matching reference before network; rejects duplicate submission. |
| NLP | `save_answer` -> [nlp.py](backend/nlp.py) `analyze_answer` | Yes: descriptive word/sentence/shared-term observations only, never a correctness score. |
| Assess | `evaluate` -> `FeedbackService.evaluate` -> `complete` -> `_request` -> `/chat/completions`; policies in [providers.py](backend/providers.py) | Wired; real access pending. Correctness/reasoning/coverage, not wording or embedding similarity. |
| Validate | `validate_assessment` | Yes: score types/ranges, reasons, exact answer evidence, confidence, findings and learning actions. Invalid core response produces no grade; invalid optional study material is omitted. |
| Follow-up | `complete_answer` -> grounded-excerpt and duplicate guards -> inserted next question | Yes: optional, at most one, nonrecursive, parent context included when assessed. |
| Finish | `finishRun` -> `/api/finish` -> `finish` -> `results` / `evaluationView` | Yes: aggregates accepted per-answer results, no new Groq request. Overall score requires all non-skipped answers confidently assessed. |
| Retry | button -> `/api/retry-assessment` -> `retry_assessment` -> original saved answer -> report rebuild | Yes: no successful-grade replay/new follow-up/quota bypass. |
| Search | `searchPage` -> `/api/search` -> `Adapter.search` -> original `search_app.search/confident` | Yes: local ONNX BGE retrieval and ready-index duplicate screening, not grading. |

### Colleague code retained and used appropriately

The existing local embedding engine is actually imported, not replaced. Original
style/specifics guards and typography normalization validate displayed optional
study drafts. Their bulk corpus-writing generators are deliberately not run by
an interview: that would modify unrelated data and consume unrelated quota.

[audit_alignment.py](../audit_alignment.py), subject-label audits, duplicate tools
and [evaluate_retrieval.py](../evaluate_retrieval.py) are offline maintenance.
Their lexical/semantic screens do not independently establish technical correctness
and were not turned into candidate grades. The inspected
[evaluation qustions.py](../evaluation%20qustions.py) and [unification.py](../unification.py)
are empty, not hidden active evaluators. Historical docstring counts are not
treated as current runtime evidence.

### Reference review scope

The recorded 18 post-screen samples cover prominent homepage specialties, not
every question in all 46 subjects. [reviewed_references.json](reviewed_references.json)
records dispositions and reasons. Examples withheld include generic function-binding
prose, outdated finalization advice, invalid Python hashtag syntax and a security
validation answer that never explains the requested integration.

The current screen withholds **10,324 rows** without changing the original corpus.
Java has **227 eligible questions: 125 Easy, 102 Medium, 0 Hard**. System Design
has no eligible pool and is visibly under review. Full-corpus correctness is not
claimed. Counts/candidates: [practice-pool-review.json](reports/practice-pool-review.json).

## 2. Changes and verification

### Additional changes in this review

| File | Reason |
|---|---|
| [feedback.py](backend/feedback.py) | Honest configured status; clear failure causes; clear stale error after success; trim accidental outer credential whitespace without displaying/saving it. This does not prove whitespace caused the previous 401. |
| [app.js](web/app.js) | Persistent test banner; actionable startup guidance using the launcher's printed address. |
| [index.html](web/index.html) | Dedicated test banner and accurate initial startup fallback. |
| [styles.css](web/styles.css) | Banner styling and long-content wrapping; existing palette/layout retained. |
| [test_review.py](tests/test_review.py) | New regressions and real-loopback HTTP session restoration without additional provider calls. |
| [test_delivery.py](tests/test_delivery.py) | Explicit backend import path for independent test execution, not dependence on the embedded runtime's paths. |
| [CI](../.github/workflows/ci.yml), [AGENTS.md](../AGENTS.md) | Run/document both offline suites. |

Earlier selection/recovery/schema/quarantine fixes remain in place; their files
and rationale are in the [delivery report](DELIVERY_VERIFICATION.md).

### Browser evidence

| Scenario | Observed outcome |
|---|---|
| Full interview | Scripted test server, clearly labelled. Questions: `==`/`equals`, `Optional`, generics. Entered a sound paraphrase, incomplete explanation and incorrect claims. Three saved answer cards, rubric reasons/evidence, findings, review topics and study actions appeared. Scripted 100/50/0 and mean 50 prove wiring, not real grading accuracy. |
| Reload results | Three cards and report restored. HTTP test proves bootstrap made no extra provider request. |
| Another Java interview | WeakReference, arrays, Comparator: distinct within session and different from the first three. |
| Previous/Next | Previous saved answer read-only; next-question draft retained exactly after returning. |
| Finish without assessment / Clear | Honest ungraded report; Clear returned to configuration. |
| Narrow layout | Settled viewport 390, scroll width 375, report table 291, three cards present. Test banner visible. Long-token case failed before CSS repair and passed afterwards. |
| Desktop | Existing desktop layout/navigation/palette visually inspected. Host screenshot capture reset the emulated viewport, so mobile claims are settled-DOM measurements, not misleading cropped screenshots. No real phone was available. |

Stock scripted study text is not evidence of topic relevance or model quality.
Production never imports that provider or silently switches to it on failure.
No new app exception was observed in the completed scripted journey; measurement
snippet errors were test-tool errors, not reported as app defects. A stopped normal
listener was restarted through the regular launcher; keep its terminal running.

### Checks

- **347 passed, 2 skipped** in the full offline suite. Skips need the separate
  ignored root CLI index; local ONNX tests ran successfully.
- Failure cases demonstrated before fixes: premature availability wording, unclear
  failure causes, stale transient errors and outer credential whitespace.
- Independent new-test run with embedded backend path removed: 17 passed before
  the final whitespace case was added; final full suite includes it.
- Dataset audit PASS: unchanged 23,490 rows and 138/138 cells, no blockers.
- Cleaner dry run: 3 existing suggestions, 0 typography changes, nothing applied.
- Workbook/provenance/fingerprint freshness, Python syntax and diff whitespace PASS.
- Previous ready-index measurement: [12 different sequences, 57 distinct questions,
  no within-session repeats](reports/delivery-selection.json).

## 3. Remaining work / safe live acceptance

**The real browser -> Groq -> meaningful report success criterion remains unmet.**
The earlier 401 was authorization failure, not quota exhaustion. This pass did not
automatically request a replacement key or retry that rejected inherited credential.

From this worktree's root, run the existing masked launcher locally:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\local_interviewer\start-groq.ps1 -Port 8785 -MaxRequests 5
```

Enter the current Groq key only at the hidden terminal prompt, without surrounding
quotes. Send the printed local URL back, **not the key**. No secret is written to
source, project files, command arguments/history, browser output, report or Git.

Then complete three actual assessments and at most one optional follow-up; inspect
the real technical judgments and specific study recommendations. No separate cheap
probe is needed. Daily quota STOP cannot be bypassed; temporary rate limits require
the indicated wait, not a paid/provider/model fallback.

Also unproven: cold installation on a colleague's separate computer, real-phone
hardware rendering and full-corpus technical correctness. Until assessed startup
is completed, the normal localhost app is practice-only. Nothing was uploaded.
