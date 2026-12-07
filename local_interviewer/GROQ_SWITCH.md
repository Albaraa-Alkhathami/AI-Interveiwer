# Groq migration — actual verification report

## Outcome and honest limit

The existing interview app is configured for Groq through a new masked-input launcher; all generation/assessment/follow-up calls share its server settings. Dataset interviews, full HTTP Groq-profile integration, grounded follow-ups and final reports were exercised locally.

**A successful live Groq connection is not claimed in this task.** The existing listener on 8768 was a stopped Gemini instance, not Groq. The agent environment had no Groq URL/model configuration and its inherited credential was not identified as a Groq-format credential. It was not sent to Groq. The user was asked to run the masked-input launcher in their own terminal and share only its printed localhost URL. No new Groq-ready listener/URL was supplied during verification. Zero live Groq requests were sent; previous Gemini/Groq failures are not reused as evidence of this new connection.

## Work preserved

AGENTS.md and current Git/local diffs were read first. This task began on feature/local-ai-interviewer-ui at f855e29 with pre-existing modified/untracked acceptance work. [before-groq-switch.json](reports/before-groq-switch.json) records that source baseline. Existing work was not reset, deleted, committed or pushed. The existing Gemini process on 8768 was left running. Only project test processes created by this task were stopped after verification. Data/model/search scripts and CSVs are unchanged.

## Connected paths and what actually ran

| Feature | UI -> implementation | Observed result |
|---|---|---|
| Startup | start-groq.ps1 -> server.main -> start_or_reuse(...reuse_existing=False) | New loopback server/settings; no reuse of old Gemini state, no process takeover or 10048 traceback |
| Specialty/difficulty | configure -> GET bootstrap -> Adapter | Actual corpus options; exact subject/difficulty validation |
| Dataset questions | Start -> POST practice -> InterviewService.create -> QuestionSelector.select | Five distinct Java questions through the real browser; balanced difficulty and saved answers |
| AI question | Source selection/start or Next -> prepare_question -> InterviewService.generate -> FeedbackService.complete | Actual HTTP transport against a test-only Groq-profile localhost fixture; source visibly names Groq; current question preparation is idempotent |
| Answer processing | Save -> POST answer -> save_answer/analyze_answer/evaluate | Answer saved once, local NLP descriptive only, model rubric/evidence/style validated before display |
| Grounded follow-up | Validated assessment -> complete_answer -> room | One follow-up quoted a specific mutex point; answer saved; no recursion/duplicates |
| Final report | Finish -> POST finish -> InterviewService.finish -> results | Four-answer mocked Groq report with explanations, evidence, strengths/gaps, improved drafts and targeted study actions; no finish-time AI call |
| Quota/error fallback | Shared provider STOP -> dataset fallback and ungraded/partial result | Whole-interview HTTP regression completed two main answers/report with only the first failed quota call; no additional provider calls or fake score |

This is not a claim that a function's presence proves a feature works. The browser and HTTP tests followed these routes. The test provider returns explicitly marked TEST FIXTURE content and is never imported by production code or used as a silent provider-failure fallback.

## Concrete fixes

1. [start-groq.ps1](start-groq.ps1) selects Groq URL/model as runtime parameters, prompts for the key privately, sets process environment only, caps requests, and starts a fresh instance. It does not silently inherit a stale Gemini key. -UseEnvironmentKey is explicit; -DatasetOnly needs no key; -CheckAI performs at most one small diagnostic.
2. [startup.py](backend/startup.py) and [server.py](backend/server.py) support --new-instance without killing a service already running. The ordinary launcher retains its default same-workspace reuse behavior.
3. [feedback.py](backend/feedback.py) rejects known provider/endpoint disagreement and inappropriate inherited Gemini reasoning settings for Groq GPT-OSS before sending credentials. Groq uses its max_tokens/low-reasoning profile, not Gemini max_completion_tokens/none.
4. Cookies are scoped by application port (interview_sid_PORT). Two instances/providers on different localhost ports no longer overwrite each other's browser cookie. A failing-first regression demonstrated the old generic sid collision, then passed with the fix. Cookie values never appear in reports/logs.
5. [interview.py](backend/interview.py) stamps the configured provider into run/report metadata; [app.js](web/app.js) shows it when assessment was requested, without claiming a successful grade where none exists.
6. A real browser run exposed a generic vendor-partnership management question misfiled as Java. [questions.py](backend/questions.py) now screens programming-specialty rows for technical anchors/code identifiers at selection time. Language-name prefixes alone do not establish relevance. The CSV is not rewritten. Current Java screen retains 330 of 431 rows; excluded rows are a heuristic relevance bucket, not an expert finding that all 101 rows are factually incorrect. [groq-relevance-screen.json](reports/groq-relevance-screen.json) records the measurement.
7. Full HTTP flows explicitly include Groq in addition to the retained generic/Gemini profiles. The two scripted judgments on near-identical sentences with/without negation are preserved as 100/0 rather than replaced by lexical similarity; this proves application wiring, not real-model semantic accuracy.

## Current evidence

- **314 passed, 2 skipped** in the full original/current suite: [pytest-groq-migration.txt](reports/pytest-groq-migration.txt).
- The original two CLI tests skip without their original ignored index; isolated real ONNX tests pass with the existing private model.
- Real browser Groq-profile mock flow: three generated main questions + one grounded follow-up, four distinct texts, four saved answers, four validated improved drafts, 4/4 report coverage and configured provider Groq. Observed JavaScript/console errors: zero. Mock scores do not prove actual model correctness.
- Real dataset flow: Java/Balanced/five main questions, five distinct texts, Easy/Medium/Hard, no reference before answer, final five review cards and an honest ungraded report. Reload retained saved answers. After relevance-filter repair, another full browser interview confirmed the observed vendor-partnership mismatch did not reappear.
- English visible text and 390px emulated report layout checked; no horizontal overflow. No physical-device/Firefox/Safari/screen-reader certification is claimed.
- PowerShell launcher parsed without syntax errors and ran DatasetOnly/CheckAI without a credential prompt or provider request. Python syntax checks pass.
- Original audit/freshness gates pass. Cleaner dry run reports zero typography changes and three pre-existing cleanup proposals, not applied. Original hashes match except the explicitly authorized root README update.

## How to run privately

From a VS Code PowerShell terminal in the repository root, first run setup.ps1 if dependencies are missing, then:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\local_interviewer\start-groq.ps1 -Port 8767 -MaxRequests 3
```

Type/paste your **Groq** key only into that hidden terminal prompt; never send it in chat or save it in a file. The default model is openai/gpt-oss-20b and the URL is Groq's OpenAI-compatible endpoint; both can be supplied with -Model/-BaseUrl. Open the printed localhost URL. Existing occupied ports are preserved and another loopback port may be selected. Keep the terminal open.

For a bounded live interview test, choose one main AI-generated question and explicitly enable AI assessment. At most three calls cover main generation, main assessment (including an optional follow-up), and follow-up assessment. If the provider returns a daily cap, no further provider calls should occur. Do not restart to bypass quota. A small successful probe proves only that completion, not daily headroom.

For dataset practice now, the task left a Groq-profile DatasetOnly server at http://127.0.0.1:8765. AI is deliberately disabled until the user supplies a Groq credential through their own launch terminal. No original Gemini process was repurposed or stopped.

## Files in this change

Added start-groq.ps1 and this report. Modified backend/startup.py, server.py, feedback.py, interview.py, questions.py; web/app.js; Groq-focused runtime documentation/template; tests/test_startup.py, test_providers.py, test_interview_flow.py, test_api.py, test_selection.py and fake_provider.py; verification evidence under reports. Earlier pre-existing local changes remain preserved; the whole git diff is not all newly authored in this task.

## Remaining user intervention / limits

- Enter a valid authorized Groq credential locally and supply the printed URL for the limited live test. Without that step, live Groq question generation, follow-up behavior, actual semantic assessment and report quality remain unverified. No success is inferred from the old Gemini server or a model-shaped test response.
- Assessment uses model judgment about factual concepts/reasoning and accepts alternative wording; word/embedding overlap is not a correctness score. Schema/evidence checks do not independently prove the model's technical conclusions.
- Source references and AI-improved drafts are fallible study aids. Runtime relevance/topic/similarity screens are heuristics, not perfect domain classification or semantic uniqueness guarantees.
- No new dependencies/SDK/database/account/public hosting were added. Sessions are memory-only and disappear on restart. The existing portable Python/runtime patch-maintenance limits remain documented.
- The updated Windows source/setup instructions are in the root README. Setup/dependency/model requirements are unchanged from the earlier successful clean-source installation; no new clean live-Groq account installation is claimed. The owner must publish reviewed source changes before teammates can receive them through git pull. No push occurred.
