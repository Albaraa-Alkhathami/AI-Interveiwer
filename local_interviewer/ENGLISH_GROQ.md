# English interview workspace and Groq integration — delivery

## Current scope and preserved work

Before editing, AGENTS.md and the actual local implementation were inspected. Git already had a modified root README and an untracked local_interviewer directory on feature/local-ai-interviewer-ui. A source baseline was recorded in [before-english-groq.json](reports/before-english-groq.json). No user changes were reset/discarded, no repository was cloned, no dataset or original search/generation implementation was rewritten, and no commit/push/deployment was performed.

The previous runtime connected dataset sampling, answer storage, optional assessment and basic follow-ups. It did not generate main interview questions, balance difficulty/topics, screen close duplicates, require a grounded follow-up excerpt, allow a follow-up skip, or supply validated improved answers. Its interface was mixed Arabic/English.

## Working implementation

| Capability | Connected implementation and result |
|---|---|
| English professional interface | Existing web/index.html, web/app.js and web/styles.css; landing/configuration/question/library/report/loading/error states are English; safe DOM text rendering retained |
| Dataset question selection | InterviewService.create -> QuestionSelector.select; exact specialty, balanced or fixed difficulty, topic preference, lexical duplicate guards and optional cached-vector screening |
| Real AI source selection | Source dropdown -> POST practice -> Handler.prepare_question -> InterviewService.generate -> shared FeedbackService.complete transport. Later slots use POST question only when needed |
| Safe fallback and provenance | Invalid/off-topic/duplicate/empty/unavailable generation retains the reserved eligible dataset question, labelled Dataset fallback with a reason; source never silently changes |
| Server-side Groq | Existing environment convention, JSON OpenAI-compatible endpoint, low reasoning effort for GPT-OSS, bounded shared call allowance and daily/auth STOP. No credential or provider URL is returned to the browser |
| Answer saving / grading | POST answer saves once, runs lexical NLP, optionally validates rubric, exact evidence, English feedback and candidate-style improved answer before returning results |
| Specific optional follow-up | Valid excerpt/focus from submitted answer plus specialty vocabulary and duplicate checks; at most one per interview; parent context supplied for its assessment |
| Skipping | POST skip records a skipped optional follow-up without an assessment call. Main questions cannot be skipped |
| Report | POST finish is idempotent and makes no provider call. Per-answer criteria/reasons, correct/incorrect/missing concepts, improved draft, topic/overall score and covered denominator, strengths/gaps/study actions; no grade for unavailable/invalid/low-confidence/skipped assessment |
| Port correctness | Windows exclusive port binding and disabled address reuse prevent an old/new application sharing the same port. A regression test proves a second server cannot bind |

Read the [architecture guide](README.md) for detailed routes, validation limits, state/security boundaries and current limitations.

## Observed verification

| Check | Observed outcome |
|---|---|
| Full original + local suite | **254 passed, 2 skipped**, [pytest-english-groq.txt](reports/pytest-english-groq.txt) |
| Skips | Original end-to-end CLI tests require the original ignored cache; the isolated real ONNX tests passed |
| Mocked provider wiring | Actual production HTTP client -> loopback scripted provider for generation and assessment, not a production mock fallback |
| AI browser interview | Three generated main questions with Easy/Medium/Hard, three explained assessments and improved drafts, one excerpt-grounded follow-up displayed and skipped, final report with 3/3 coverage and skipped=1 |
| Important test interpretation | Scripted fixture scores/content were clearly marked TEST FIXTURE. They prove wiring/validation/arithmetic, not actual Groq authentication, reasoning accuracy or production latency |
| Dataset browser interview | Five distinct Java questions, all three difficulty levels and varied detected topics; all answers saved; five final review cards; honest ungraded 0/5 report with assessment disabled |
| AI disabled browser behavior | Selecting AI generated questions and starting returned a visibly labelled Dataset fallback and English explanation, not a dead button or fabricated model response |
| English UI | Actual rendered configuration/questions/feedback/report text checked for Arabic script; all passed. Original user-entered text is intentionally preserved rather than mistranslated |
| Dataset audit | PASS, 23,490 rows, no blockers, 138/138 subject/difficulty cells |
| Cleaner | Dry run only; zero typography issues and three existing cleanup proposals, not applied |
| Freshness | Workbook, provenance and recorded index fingerprint PASS; no artifact rebuild was needed |
| Syntax and whitespace | Python syntax and git diff checks pass |
| Original file hashes | All original file hashes match except the explicitly authorized root README update; no added files outside the frontend directory |

Meaningful tests cover fixed/balanced difficulty, topic variety, normalized/near/vector duplicates, refusal to pad sparse pools, false in-domain claims, generated duplicate/off-topic fallback, idempotent generation, per-answer schema/evidence/improved-answer rejection, save/replay isolation, one follow-up limit, parent context, skip restrictions, report coverage/averages and shared generation/assessment budget/STOP.

## Reference review, not false certification

[reference-review.json](reports/reference-review.json) records a full read-only corpus screen:

- 136 exact shared-answer groups, involving 963 rows (827 beyond the first in each group).
- 3,283 possible generic references under the current lexical screen.
- The generic count is a heuristic flag, **not** a count of factually incorrect answers. No full expert factual review or bulk rewrite is claimed.

References are collapsed, explicitly unverified, and individually flagged for sharing/low question-specific lexical content. AI grading does not assume references are correct and does not score by wording/embedding similarity. AI-improved answers also carry an unverified-draft warning. Invalid AI responses do not become an invented score or a reference presented as an improved answer.

## Installation and credentials

Use the [root README](../README.md): git status/pull, setup.ps1, process environment, start.ps1 and http://127.0.0.1:8765. Go Live is not the application runner. Setup, requirements lock and original model remain compatible; this change introduced no new third-party dependencies. Runtime/model/cache files remain ignored and reproducible.

The private key is entered using masked PowerShell input, stays in process environment, and is never saved by the application. The nonsecret endpoint/model examples are in [.env.example](.env.example), which is documentation only, not a loaded secret file. The shared request cap example is 12; failures consume calls, and daily quota/authentication failure stops all further AI calls. No automatic retry, auth probe or budget probe is performed.

**No real Groq or paid AI request was made during this work, and no real credential was used in tests.** Real account authentication, quota headroom and model-output quality remain unverified. A disclosed credential must be revoked and replaced locally; its value is not copied into any file, command, report or log.

## Files changed or added

Modified: root README; local README and .env.example; backend/adapter.py, feedback.py, interview.py, server.py; web/app.js, index.html, styles.css; tests/test_api.py, test_feedback.py, test_interview_flow.py, fake_provider.py; current-status documentation and new verification reports.

Added: backend/questions.py; tests/test_selection.py, fixture_data.py and run_demo.py (test-only); this report and the source/test/reference/browser evidence under reports. Original combined_dataset.csv, search_app.py, generation prompts, manifests, workbook and provenance are unchanged.

## Remaining limits

- Source is still local/untracked; the owner must review and publish it before a colleague can receive it through git pull. This work deliberately did not commit or push.
- Topic/language/relevance/near-duplicate guards are heuristics. BGE semantic checks are conditional on model readiness and a free inference lock. They reduce repetition, not prove perfect semantic uniqueness or subject correctness.
- Difficulty labels come from the existing corpus; a balanced plan mixes those labels rather than independently certifying their educational calibration.
- No live Groq evaluation quality test was performed. JSON/evidence/style checks do not prove model conclusions technically correct or eliminate all prompt injection/hallucination.
- Interviews are memory-only and disappear at restart; no persistent history or accounts were added.
- Available Chromium browser was tested; no claim of physical-device, Firefox/Safari or screen-reader certification.
- Portable CPython remains the existing pinned 3.12.8 build. Dependency tests/scans do not certify runtime/OS/model security. The server remains localhost development only, with no public hosting configured.
