# Interview Studio — architecture and security

See the [root README](../README.md) for Windows setup and masked Groq configuration. This is the existing vanilla HTML/CSS/JavaScript application with a Python loopback API, not a separate frontend project. All interface text, status messages and reports are English. User-entered text remains unchanged when quoted.

## Current execution map

| Browser feature | Route and implementation |
|---|---|
| Specialty / capability list | GET /api/bootstrap -> Handler.do_GET -> original Adapter dataset loader; FeedbackService.public_status does not probe Groq |
| Dataset interview | POST /api/practice -> Handler.dispatch -> InterviewService.create -> QuestionSelector.select |
| First generated question | The same practice request creates a diverse fallback plan; Handler.prepare_question invokes InterviewService.generate outside the global session lock |
| Later AI question | POST /api/question -> prepare_question -> generate; only the current unanswered slot may generate; successful/fallback results are idempotently reused |
| Answer and assessment | POST /api/answer -> save_answer -> local NLP -> FeedbackService.evaluate -> complete_answer |
| Grounded follow-up | Validated excerpt/focus from the submitted answer; complete_answer checks topic vocabulary and session duplication before inserting at most one |
| Skip follow-up | POST /api/skip -> save_answer(skip=True); no grading request; main questions cannot be skipped |
| Final report | POST /api/finish -> InterviewService.finish; results() renders per-answer evidence, improved drafts, scores/coverage and linked study actions; no new AI call |
| Semantic library | POST /api/search -> original search_app.search/confident through Adapter.search; never used to grade answers |

## Main source files

- [questions.py](backend/questions.py): English corpus screen, exact/near-duplicate guards, optional BGE screening, heuristic topic balancing and generated-question validation.
- [interview.py](backend/interview.py): ephemeral run state, selection, on-demand generation, explicit fallback, answer/skip transitions, follow-up limits and final aggregation.
- [feedback.py](backend/feedback.py): environment configuration, shared generation/assessment request budget, no-redirect transport, daily STOP, English rubric/evidence/improved-answer schema.
- [server.py](backend/server.py): loopback routing, sessions, CSRF, Host/Origin protection, bounded request processing and exclusive port ownership.
- [adapter.py](backend/adapter.py): original data/model/search integration; paths redirected only in memory to new-directory cache/model artifacts.
- [nlp.py](backend/nlp.py): offline descriptive text statistics, never correctness scoring.
- [app.js](web/app.js), [index.html](web/index.html), [styles.css](web/styles.css): pages, source/assessment controls, API client, safe text rendering and the existing centralized design tokens.

## Selection and reference policy

Balanced mode cycles available Easy/Medium/Hard levels and prefers less-used detected topics. Fixed-level mode deliberately preserves its selected difficulty. The selector samples without exact repeats, rejects close normalized/sequence/token matches, and rejects dataset vector cosine >=0.92 when cached vectors are available. New generated/follow-up text also uses the local embedder for close-match checks when ready and not busy. No model download or paid request is made for those local checks.

Topic inference, lexical relevance, English screening and cosine cutoffs are heuristics, not guarantees of subject correctness or perfect semantic deduplication. During warm-up/busy inference, lexical guards remain active. Too-small distinct pools fail clearly rather than being padded with repeats. Generated JSON must match the requested subject, concrete difficulty and target topic; its question must be nonempty, English-screened, sufficiently clear/long, vocabulary-grounded and different from session questions. The reserved dataset plan is included in duplicate checks so fallback cannot reintroduce an earlier generated question.

References are never certified as facts. Reused references and low lexical question-specificity receive warnings. Non-English reference display is omitted where detected. No source CSV/answer is rewritten. The grader treats references as fallible context and accepts technically correct alternative answers. Improved answers are validated study drafts, not guaranteed truths.

## Groq and assessment contract

Groq uses the existing OPENAI_API_KEY / OPENAI_BASE_URL / OPENAI_MODEL environment convention. Set INTERVIEW_AI_ENABLED=1 explicitly; otherwise local practice works and AI generation falls back with a visible notice. The app never loads a key file. The browser never receives the credential, provider URL or authorization header. HTTPS is required except loopback HTTP for a local/test provider; embedded URL credentials, query strings and redirects are rejected. Proxies are disabled for credential-bearing provider calls.

Generation (maximum 700 output tokens) and assessment (maximum 2,600) use one shared process allowance, default 20, configurable 0–100 with INTERVIEW_AI_MAX_REQUESTS. Failures count. Calls are single-flight, never automatically retried, and use a 20-second socket timeout. GPT-OSS requests set reasoning_effort=low. A per-day 429 or 401/403 stops all subsequent provider calls. Do not restart to bypass provider limits or infer quota reset from a cheap probe. A request cap is not a price guarantee or a provider token bucket.

Assessment JSON requires correctness/reasoning/coverage integer 0–4 scores, English explanations, actual answer excerpts, strengths, missing/incorrect concepts, specific study actions, confidence and a 120–220-word plain-prose first-person improved answer. The original answer guards are reused read-only for unsafe specifics/style checks. Typography is normalized. No reference-word/embedding similarity contributes to grades. An invalid schema, empty/truncated response, unsupported language, fabricated quote or invalid improved answer yields a saved answer and a clear error with score=null.

A follow-up must cite an exact excerpt, connect its focus and question to that excerpt and share a technical point with the specialty's vocabulary. It is optional, nonrecursive, deduplicated against the session, and limited to one per interview. Parent question/answer context is included when assessing it. Skips are recorded but not graded. Final averages include only valid sufficiently confident assessments, with explicit graded/answered coverage and skip counts. Low-confidence findings are not aggregated as established conclusions.

No schema validator independently proves technical correctness or defeats all prompt injection. Inputs are quoted untrusted data, never executable instructions; outputs are never run or inserted as HTML. Real-model accuracy still requires separate, authorized evaluation.

## Local security and state

Startup now uses [startup.py](backend/startup.py): probe a minimal session-free health route, verify a hashed workspace identity, reuse the same workspace instance, or try up to five loopback ports without terminating another process. [ai_diagnostics.py](backend/ai_diagnostics.py) powers the explicit --check-ai command: configuration-presence flags only, no request on missing settings, otherwise at most one small completion. Existing servers retain their original environment/code until intentionally restarted. See [STARTUP_FIX.md](STARTUP_FIX.md) for the actual port/conflict and live Groq test results from this repair.

Exclusive IPv4 loopback binding prevents two old/new application instances from sharing one port. Host allowlisting, exact Origin matching, Fetch Metadata, HttpOnly/SameSite=Strict cookies, session-bound CSRF, JSON-only mutations, no CORS grants, and a strict three-asset static allowlist remain enabled. CSP forbids inline scripts; frame denial, no-store, nosniff, no-referrer and restricted browser permissions are set. There are no shell, upload, arbitrary URL or user-code-execution endpoints.

State is bounded process memory: 100 sessions, one-hour idle expiry, 120 HTTP requests/minute globally, 12 handlers, 16 KiB bodies, 6,000-character answers subject to the byte limit, ten main questions plus at most one follow-up. Browser timeout is 30 seconds; socket reads are bounded. Generation and provider calls do not hold the global session lock. Replays cannot resubmit an answer or regenerate an already prepared slot. Restarting clears interviews; there is no persistent history, identity system or database.

This is HTTP development on localhost, without TLS or user authentication. The OS account/local software are trusted. The portable CPython installation remains the pre-existing pinned 3.12.8 runtime; package scans do not audit its security. Maintain/update it and use a production server/security review before any future public deployment. No public deployment is configured.

## Verification and handoff

Use the root README commands for the complete offline/fake-provider test suite and original read-only dataset/freshness checks. New tests cover topic/difficulty diversity, lexical/vector duplicates, generated domain/duplication rejection, reference warnings, actual HTTP generation, schema/improved-answer rejection, budget and daily STOP sharing, idempotence, follow-up context and skipping, exclusive port binding and final report arithmetic. tests/conftest.py disables live AI. tests/run_demo.py is TEST ONLY and hosts the actual app against a scripted localhost provider; production never imports that fixture or uses it on failure.

Read [ENGLISH_GROQ.md](ENGLISH_GROQ.md) for observed browser/test outcomes and limitations. Older delivery reports are historical. The frontend sources are currently untracked; they must be reviewed and published by the owner before colleagues can obtain them via git pull. This task does not commit or push.
