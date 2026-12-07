# Localhost acceptance report — Gemini target

> Historical Gemini acceptance record. The requested provider has since changed to Groq; see [GROQ_SWITCH.md](GROQ_SWITCH.md) for the current startup, verification and live-credential status. This file is preserved as evidence of the previous task, not overwritten as a new live-provider success.

## Overall conclusion

**The local application and complete interview workflows were exercised successfully. The site is NOT fully ready for live Gemini use with the credential inherited by this agent process. Google rejected that credential as invalid/expired.** No successful live Gemini-generated question, assessment or follow-up is claimed. A scripted Gemini-compatible localhost fixture proves wiring/validation/report arithmetic, not real model quality.

## Repository and protection

- Working folder: the user's currently open AI-Interveiwer checkout; no repository was cloned again.
- Initial Git state was clean at local commit `f855e29` (some interface), on `feature/local-ai-interviewer-ui`.
- [before-acceptance.json](reports/before-acceptance.json) records source hashes before this task. Existing work was not deleted/reset. Source data, original search/generation scripts and dependency manifests were not rewritten.
- No commit, push, PR or public deployment was performed. A colleague receives these changes via git pull only after the owner publishes the reviewed source. Fresh-install evidence below is a local source export, not a claim of a remote GitHub pull.

## Acceptance criteria

| Criterion | Status | Actual evidence |
|---|---|---|
| Server starts and prints a correct URL | PASS | start.ps1 started 127.0.0.1:8765. Repeating it reused the verified same-workspace instance without WinError 10048 or a second server |
| Designed frontend opens | PASS | Real browser rendered English HTML/CSS/JavaScript, navigation/forms and interview room, not a directory listing/raw data |
| Interview starts with appropriate nonrepeated questions | PASS locally | Java/Balanced/five main questions; five distinct texts; Easy/Medium/Hard; exact original specialty/difficulty metadata and question/reference matching covered by tests |
| Answers and navigation preserve work | PASS | Actual Previous/Next restored an unsent draft, previous submitted answer stayed readonly, five saved answers and review cards survived reload |
| At least one live Gemini-generated question | NOT PASS / credential blocked | One bounded completion returned HTTP 400. Read-only diagnostics confirmed Google rejected the inherited environment API key. No successful generation is asserted |
| Grounded follow-ups | PASS in local mocked Gemini flow; NOT VERIFIED with live Gemini | Actual production UI/client over loopback produced an excerpt-grounded follow-up about mutexes, accepted/saved its answer, and did not recurse. Provider output was explicitly TEST FIXTURE |
| Useful explained final report without fake scores | PASS locally; live Gemini grading blocked | Fixture flow produced criteria, reasons, actual excerpts, strengths/gaps, improved drafts, topic coverage and study actions. Real-failure fallback flow ended ungraded with score=null, not a synthetic zero |
| Automated tests and complete browser flow | PASS locally | Full original + current suite: 288 passed, 2 skipped. Complete five-question local and four-answer mocked Gemini interviews reached reports; no browser console/page errors observed |
| Colleague can install/run from instructions | PASS in clean-source simulation | New source export without project runtime/model/cache; setup downloaded official portable Python, pinned packages and hash-verified model; fresh server on 8769 ran an interview through its report. Fresh isolated tests: 286 passed, 2 skipped, with two semantic tests intentionally excluded during first indexing; those two real ONNX tests passed in the main full suite |

The two ordinary skips are original CLI index tests requiring their separate original ignored cache. They are not removed to make the suite green.

## Actual end-to-end routes

| Step | Browser -> route -> implementation |
|---|---|
| Open/configure | home/configure -> GET bootstrap -> Handler.do_GET / Adapter / FeedbackService.public_status |
| Dataset selection | configure -> POST practice -> InterviewService.create -> QuestionSelector.select |
| First AI question | configure -> POST practice -> Handler.prepare_question -> InterviewService.generate -> FeedbackService.complete |
| Later AI questions | Next -> POST question -> prepare_question/generate; preparation is idempotently reused |
| Save/assess | room -> POST answer -> save_answer / analyze_answer / FeedbackService.evaluate / complete_answer |
| Follow-up | validated assessment follow_up -> exact evidence/focus and duplicate/topic checks -> room; answer uses parent context |
| Optional skip | room -> POST skip -> save_answer(skip=True); no provider grading call |
| Finish/report | finishRun -> POST finish -> InterviewService.finish -> results; no additional provider request |

## Live Gemini test, exact limits and outcome

The environment inherited by this agent process had a key but no OPENAI_BASE_URL/OPENAI_MODEL and AI disabled. The user's separate terminal configuration is not automatically inherited here. No key was requested in chat, printed, copied into commands, or saved. Nonsecret model information was requested separately; no response arrived during the test.

For the bounded live test only, a temporary process used:

- Gemini OpenAI-compatible endpoint `https://generativelanguage.googleapis.com/v1beta/openai/`.
- Publicly documented `gemini-3.5-flash-lite`, because the historical fixture model `gemini-2.5-flash` is now deprecated/rerouted according to current Google documentation. This was a stated test assumption, not a silently substituted application model.
- The existing inherited environment credential, never displayed.
- A maximum of four calls in the acceptance server, and immediate STOP after its failed probe.

Observed network operations:

1. **One completion request**, capped at 256 output tokens: HTTP 400. The test server stopped provider calls; no generation retry followed.
2. **One read-only model metadata request** through OpenAI compatibility: also HTTP 400; no completion tokens requested.
3. **One final read-only native model metadata diagnostic** to distinguish credentials from payload failure: Google reported an invalid/expired API key. Only a fixed category and boolean diagnostics were printed; no provider body or credential was exposed.

**Total: three small live HTTP requests; exactly one completion attempt; no successful live generation and no further provider retries/model switches/paid fallback.** Final root application is local/dataset-capable; real AI needs the user's valid configured Gemini environment.

The new error handling recognizes Gemini invalid-key HTTP 400 as authorization rather than misleadingly blaming generation parameters. It also distinguishes daily/zero free-tier quota, cooldowns, region constraints and unavailable models, without leaking raw error bodies. Safe server output reported only provider/category/HTTP status; observed browser errors were zero for valid local/mock paths.

Evidence: [live-gemini-acceptance.json](reports/live-gemini-acceptance.json), [live-gemini-model-check.json](reports/live-gemini-model-check.json), [live-gemini-native-check.json](reports/live-gemini-native-check.json). Earlier generic HTTP-400 classification is preserved as chronological evidence, not rewritten as a successful test.

## Browser checks

- Local five-question interview: five unique question texts, all three difficulty levels, saved answers, readonly previous answer, in-page draft restoration, no reference before answer, and five final cards after reload.
- Mock Gemini-compatible flow: three generated main questions plus one grounded follow-up, four saved answers and validated improved drafts, 4/4 coverage, explicit TEST FIXTURE content. Authoritative run JSON contained four distinct question texts; the follow-up answer was present.
- Live-failure flow: AI source selection responded with an English failure and Dataset fallback, then saved an answer and produced an honest ungraded report. Provider count stayed at one in that stopped test process.
- English render checked on home/configuration/question/report. Existing user text is preserved rather than falsely translated.
- Desktop and 390px emulated mobile view: home/configuration/room/report had no horizontal overflow. Exactly one question and one answer box were present in the room. No physical-device, Firefox/Safari or screen-reader certification is claimed.

## Fresh installation proof

The proposed current sources were exported under ignored cache/fresh-checkout-577981d44f without copying the project's runtime/model/vector cache. Setup downloaded a new Python runtime, installed pinned dependencies (public pip download cache could be reused), and downloaded/verified ONNX/tokenizer hashes. It did not use a user-specific source path in application code. A new isolated Python executable served the fresh copy on 8769; a complete interview worked while semantic indexing warmed.

Fresh tests excluded only test_semantic.py to avoid starting a second concurrent first-index build; main-tree tests exercised the real local ONNX implementation. This proves the documented installation and dataset workflows, not remote publication or a new Gemini account's quota/model access.

## Data, tests and remaining limits

- Main full suite: [pytest-acceptance.txt](reports/pytest-acceptance.txt), 288 passed / 2 skipped.
- Fresh source tests: [pytest-fresh-acceptance.txt](reports/pytest-fresh-acceptance.txt), 286 passed / 2 skipped, with the two separate real semantic tests excluded as noted above.
- Original read-only audit: PASS, 23,490 rows, 138/138 cells, no blockers. Cleaner dry run showed zero typography fixes and three existing proposals; nothing applied.
- Workbook/provenance/index fingerprint freshness: PASS. No dataset/artifact rebuild or token-spending maintenance generator was run.
- Topic/language/relevance/near-duplicate checks remain heuristics, not a guarantee of factual correctness or perfect deduplication. References and AI-improved drafts are explicitly unverified.
- Memory-only sessions are lost on restart. No database/history/account system was added.
- Portable CPython remains the existing pinned 3.12.8 build; dependency tests do not certify runtime/OS security. The app is localhost development only, not public-production-ready.

## Changes in this task

Modified: root README; local README and .env.example; setup.ps1 (disable slow PowerShell download progress rendering); backend/feedback.py (safe failure log); backend/providers.py (Google HTTP-400 credential/location classification); tests/test_providers.py and tests/test_api.py (provider failures and no early reference disclosure).

Added: tests/live_acceptance.py (explicit capped live harness, never imported by production), this report and acceptance/source/live/fresh-test evidence. Original dataset/search/generation logic and dependency manifests were not modified. Diagnostic scratch scripts stay in ignored cache, not the deliverable code path.

## Required user action

Run from the user's own correctly configured PowerShell terminal with a **valid Gemini key for that Google API project**, the OpenAI-compatible Gemini URL and an enabled model. Do not paste the key into chat. Follow the masked-input instructions in the root README. Restart the original server deliberately or choose an unused port so new environment settings are actually inherited. Do not repeatedly probe a rejected key or an exhausted free tier.
