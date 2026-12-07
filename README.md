# AI-Interveiwer — Interview Studio (Groq)

An English, localhost-only technical interview website using the existing dataset and local BGE question search. All optional AI question generation, explained assessment and grounded follow-ups use the **same server-side Groq configuration**. No key is bundled, written to files or sent to the browser.

## Windows: pull, install and run

Requirements: Windows x64, Git, PowerShell 5.1+, and internet access for first-time software/model setup. Node and system-wide Python are not required. Open **VS Code > Terminal > New Terminal** in the repository root:

```powershell
git status --short
git pull --ff-only
powershell -NoProfile -ExecutionPolicy Bypass -File .\local_interviewer\setup.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\local_interviewer\start-groq.ps1
```

The Groq launcher asks you to enter **your Groq key in a hidden terminal prompt**. The input is never echoed or saved. Keep the terminal running and open the **exact localhost URL printed**, normally http://127.0.0.1:8765 or the next available loopback port.

Do not discard teammate changes to make pull succeed. Coordinate conflicts. Source changes reach colleagues only after their owner reviews/commits/publishes them; this agent does not push. The existing changes were preserved.

**Do not use Go Live.** It cannot run the Python API. The correct server serves the designed frontend, CSS/JavaScript and API together, not a file listing.

### Private Groq configuration

The runtime always reads OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL and OPENAI_PROVIDER from its process environment. The convenience launcher fills these from its runtime parameters and the hidden prompt:

| Runtime setting | Groq launcher default |
|---|---|
| Base URL | https://api.groq.com/openai/v1 |
| Model | openai/gpt-oss-20b |
| Provider | groq |
| GPT-OSS reasoning | low |
| Process request cap | 12, including failed calls |

The endpoint follows [Groq OpenAI compatibility](https://console.groq.com/docs/openai), and model availability must match your account. Change nonsecret settings explicitly if needed:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\local_interviewer\start-groq.ps1 -Port 8767 -MaxRequests 3 -Model 'openai/gpt-oss-20b' -BaseUrl 'https://api.groq.com/openai/v1'
```

For a live smoke test, choose **one main question**; three calls can cover its generation, assessment and one answered follow-up. For five AI-generated main questions plus assessment and one follow-up, up to eleven calls may be required. A request cap is not a price or quota-headroom guarantee.

Do not paste a key into chat, source code, README, .env, command history or GitHub. [.env.example](local_interviewer/.env.example) documents nonsecret variable names/defaults only; the app does **not** load credential files. The key should belong to Groq, not the previous Gemini provider.

If you already set a Groq key securely in this exact terminal's environment, you can explicitly use it:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\local_interviewer\start-groq.ps1 -UseEnvironmentKey
```

The default deliberately prompts again instead of silently inheriting a stale Gemini credential. For one small connectivity check only (no web server), use `-CheckAI`; it allows at most one capped completion and no retries. Do not repeat it after auth/daily-quota failure.

### Existing servers and WinError 10048

The Groq launcher starts a **fresh instance** so your newly entered credential/provider settings are not ignored by an old Gemini process. Occupied ports are left alone; up to five loopback alternatives are tried. It never stops another program or reuses the old provider instance.

The generic `start.ps1` remains available for already configured environments and reuses verified same-workspace instances. Use `--new-instance` if changed environment settings must take effect. A server already running keeps its original code/environment until intentionally restarted. Read the printed URL, not a guessed port. Ctrl+C in a server's own terminal stops that server and clears its memory-only interviews.

For **local dataset practice without a key or AI calls**:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\local_interviewer\start-groq.ps1 -DatasetOnly
```

Setup creates isolated ignored runtime/, models/ and cache/ directories, installs the exact package lock, downloads the original BAAI model and verifies file hashes. No developer-specific username/path or existing machine cache is required. First indexing takes several minutes; interviews from the dataset work while the semantic model warms.

## Interview behavior

1. Select the actual specialty, question count and difficulty plan. Balanced rotates available Easy/Medium/Hard labels and varies detected topics. Fixed difficulty intentionally stays at its selected level.
2. Choose **Questions from dataset** or **AI generated questions**. Local selection rejects exact/close lexical repeats and uses existing BGE vectors for semantic screening when ready. If too few distinct questions exist, reduce the count; the app does not pad with repeats.
3. Groq receives the specialty, actual difficulty, target-topic keywords and session question list. The returned question must pass schema, English, content/length, topic-vocabulary grounding and session duplication guards before display. Failure uses an appropriate labelled **Dataset fallback** with a reason, never a dataset question falsely labelled as AI-generated.
4. **Enable AI assessment** is explicit, separate consent. The server sends relevant question/answer/reference/parent context to the configured provider; credentials never reach the browser.
5. Save an answer before continuing. Previous/Next preserves submitted answers and in-page drafts. Saved answers are readonly and never resubmitted on review/reload. References stay hidden until the question is answered.
6. At most **one optional follow-up per interview** can be inserted. It must quote a specific technical point from the answer, relate its focus/question to that point, and pass repetition checks. Its answer is stored in the session; it cannot recurse. Skip records a skip without a grading request.
7. Finish to see per-answer reasons/evidence, what was correct/incorrect/missing, an improved candidate draft when validated, topic/overall scores with explicit coverage, strengths/gaps and study actions. The configured assessment provider is shown in the report. Finishing/reviewing makes no extra AI call.

## Meaning-based assessment, not reference-word matching

The model is instructed to judge factual technical claims, reasoning and coverage independently of wording overlap; alternative correct approaches are valid. The backend does **not** calculate answer correctness from token overlap or embedding similarity. Local NLP counts are descriptive only. Provider rubric scores/explanations/evidence are strictly validated before use.

Corpus references can be generic, repeated or wrong. They are explicitly labelled **unverified study material**, not ground truth. AI-improved drafts also require review. Validation catches malformed/unsupported responses, invented excerpts and invalid improved-answer style, but cannot independently certify model reasoning or factual conclusions.

Invalid, failed, disabled, skipped and low-confidence assessments never become fabricated scores. Partial reports show assessed/answered coverage; skips are separate. No successful assessment means no numeric grade or invented personalized findings.

## Quota/failure policy

Generation and assessment share one process request cap; failures consume allowance. There is no automatic retry/correction/model switch/provider switch/paid upgrade.

- Daily quota, zero free-tier quota, auth/permissions and unavailable models stop further provider calls.
- Temporary minute limits use the hinted cooldown; the app does not retry in the background.
- An interview already started can continue with dataset fallback questions after provider failure and finish with saved answers and honest ungraded/partial feedback.
- Small successful probes do not prove remaining daily headroom. Do not restart merely to bypass a provider STOP or quota.

The interface remains English and responsive. Session answers stay only in server memory, expire after inactivity and are lost on restart. No accounts, history database, analytics or public hosting are added.

## Tests and handoff

```powershell
.\local_interviewer\runtime\python\python.exe -B -m pytest tests local_interviewer/tests -q -p no:cacheprovider --basetemp=local_interviewer/cache/pytest-manual
.\local_interviewer\runtime\python\python.exe -B .\local_interviewer\check.py audit
.\local_interviewer\runtime\python\python.exe -B .\local_interviewer\check.py clean
.\local_interviewer\runtime\python\python.exe -B .\local_interviewer\check.py freshness
```

Tests disable live AI and run scripted localhost provider fixtures. Full HTTP flows now explicitly cover the Groq profile, as well as retained generic/Gemini profiles: question selection, duplicate guards, saved answers, quoted follow-ups, JSON/style validation, quota fallback through the report, provider-score preservation and aggregation. Fixture judgments do **not** establish real Groq semantic accuracy. Two original CLI tests may skip without their separate original ignored index; isolated real ONNX tests still run after setup.

See [the current Groq verification report](local_interviewer/GROQ_SWITCH.md) and [architecture/security](local_interviewer/README.md) for what was actually tested versus what awaits your valid local credential. No new provider SDK/dependency is required. The existing private CPython 3.12.8 build needs separate patch/security maintenance before future public deployment; this is localhost development only.
