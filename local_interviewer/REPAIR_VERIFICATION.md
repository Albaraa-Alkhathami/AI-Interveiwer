# Interview selection and report recovery verification

Historical recovery pass. The later [delivery verification](DELIVERY_VERIFICATION.md)
supersedes its pool counts, test totals and browser limitations.

## Baseline and preservation

The original checkout was clean on `feature/local-ai-interviewer-ui`, commit
`1b1ca06`. Changes were made in an isolated worktree, fast-forwarded to that
same commit before editing. No dataset, workbook, provenance, model source,
colleague changes, credentials, or upstream branches were modified. Nothing
was pushed. Test-only model/index copies are ignored.

## Findings and fixes

| Finding | Repair |
|---|---|
| The existing selector already shuffled the entire eligible pool, not the first five CSV rows. Mixed difficulty nevertheless always used Easy/Medium/Hard in that order, so a one-question mixed interview was always Easy. No cross-interview history existed. | Shuffle difficulty priorities and final presentation; sample the entire eligible subject pool, prioritizing unseen then oldest recently used IDs. Maintain a bounded history per browser session. |
| Java has 431 raw rows but only 330 pass existing English/technical eligibility screening: 188 Easy, 140 Medium, **2 Hard**. Balanced runs therefore necessarily reuse Hard questions across interviews. | Expose eligible per-level counts and the scarcity explanation. Never pad with duplicate questions; insufficient within-session diversity returns an actionable error. Preserve exact subject filtering and lexical/BGE near-duplicate guards. |
| Assessment defaults OFF, independently of AI question generation. `/api/finish` aggregates saved evaluations; it does not call Groq. Disabled or rejected evaluations therefore cannot produce a technical report. | Make practice-without-assessment explicit beside the start button and in its label. Explain incomplete reports rather than implying grading succeeded. |
| Saved failed assessments could not be retried, and a finished report was cached permanently. A partial report could show an overall grade based on only successful answers. | Add guarded `/api/retry-assessment`, using the original saved answer/reference. Rebuild finished reports after retries, forbid duplicate successful retries, suppress follow-ups during retries, respect shared budgets/cooldowns/daily STOP. Withhold overall scores until all non-skipped answers are confidently assessed. |
| Transport/schema failures were insufficiently identifiable in diagnostics. | Record safe connection/schema error codes, reject empty, truncated, malformed or invalid assessments, preserve answers and expose retry controls without manufacturing feedback. |

Recent history is session-local and bounded to 30 IDs. It is a preference, not an
absolute exclusion: scarce levels must eventually be reused. Within-session
duplicates remain prohibited. BGE screening runs only when local vectors are
ready; otherwise the interface explicitly identifies lexical-only screening.

## Actual execution map

| Component | Used during the website flow? |
|---|---|
| `search_app.py` dataset reader via `backend/adapter.py` | Yes: reads `combined_dataset.csv` for interview selection. |
| Local BGE ONNX embeddings/cosine | Yes: semantic library search and near-duplicate screening when ready. Not answer grading. |
| `backend/nlp.py` | Yes: word/sentence counts and shared terms; descriptive only, never a correctness grade. |
| `backend/feedback.py` + `providers.py` | Yes, if assessment enabled: sends question, user answer, untrusted reference and context to Groq; validates JSON, rubric, quoted evidence, confidence and study-answer style. |
| Offline audit, alignment, deduplication, retrieval evaluation and dataset generators | Not invoked by the interview/evaluation routes; they maintain or inspect the corpus separately. |
| `evaluation qustions.py` | Empty; no active evaluator or website integration. |

Grading accepts technically valid alternative wording. Dataset references are
explicitly unverified context, not ground truth. Correctness, reasoning and
coverage are each scored 0-4; question score is their sum / 12 * 100. Overall is
the mean of all non-skipped question scores and is unavailable if any assessment
failed or needs review. The report includes per-question explanations/evidence,
correct points, missing/wrong concepts, aggregated strengths/weaknesses, distinct
review topics, specific study actions, coverage and calculation method.

## Evidence

| Check | Observed outcome |
|---|---|
| Regression tests written/run before logic changes | 10 failed, 1 passed: fixed Mixed start, missing retry route, partial overall grade, missing explicit review-topics field. |
| Full repository + website suite | **329 passed, 2 skipped**. The skipped root CLI tests require the root ignored index. Local adapter ONNX tests ran successfully. |
| Real corpus, ready BGE, 12 consecutive Java interviews of five questions | **12 different sequences, 43 distinct questions, zero within-interview repeats**; difficulty splits 2/2/1 in varying order. [Measured IDs and counts](reports/selection-recovery.json). |
| Three submitted answers with scripted provider judgments | HTTP integration preserved distinct 100/50/0 scores and explanations for correct/partial/incorrect fixture responses; overall 50 and all report sections. This proves wiring, NOT real model grading accuracy. |
| Failure tests | Empty/invalid JSON/evidence, authentication, quota STOP, saved-answer retry after finish, successful-retry replay rejection, low confidence, shared budget and skipped follow-ups covered. |
| Dataset audit | PASS: no blockers; 23,490 rows and 138/138 coverage cells unchanged. |
| Cleaner dry run | Existing 3 mechanical suggestions, 0 typography; no dataset changes applied. |
| Freshness / diff whitespace | PASS: workbook, sidecar and fingerprint match; `git diff --check` clean. |
| Live Groq assessment | One authorized external request to `openai/gpt-oss-20b` returned **HTTP 401 authorization**; no score, no retry/fallback. A preceding sandboxed connection attempt failed before obtaining a provider response. [Safe diagnostic](reports/live-groq-recovery.json). No credential displayed or saved. |
| Browser | Real Chrome opened the local application and setup page. Direct browser host was unavailable; native automation subsequently refused with `Computer Use was not approved to use Google Chrome`. Full UI-to-report validation could **not** be completed. No claim of a successful browser report or real Groq grading is made. The test-only server was stopped. |

Windows temp-directory ACL errors affected intermediate test invocations. The
final full suite passed with `--basetemp=local_interviewer/cache/pytest-recovery-final`,
an ignored, workspace-local temporary directory. The installed isolated Python
runtime was reused read-only with this worktree's import paths explicitly first.

Reproduce offline tests with a configured Python environment:

```powershell
python -m pytest tests local_interviewer/tests -q
python audit_dataset.py combined_dataset.csv
python clean_answers.py
python check_freshness.py
```

`tests/live_groq_check.py` is opt-in, caps itself at one real assessment, reads
credentials only from the environment, and never runs under pytest. A valid
Groq credential/configuration and approved browser access are still required
to complete real-provider and final UI acceptance.
