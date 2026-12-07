# AI-Interveiwer — Interview Studio

An English, localhost-only technical interview workspace built around the existing CSV and local BGE search engine. Choose **Questions from dataset** or **AI generated questions**, answer one question at a time, optionally use Groq assessment, and finish with an explained learning report.

## Run in VS Code on Windows

Requirements: Windows x64, Git, PowerShell 5.1+, and internet access for first-time package/model setup. System Python and Node are not required. Open **Terminal > New Terminal** at the repository root.

```powershell
git status --short
git pull --ff-only
powershell -NoProfile -ExecutionPolicy Bypass -File .\local_interviewer\setup.ps1
$env:INTERVIEW_AI_ENABLED = '0'
powershell -NoProfile -ExecutionPolicy Bypass -File .\local_interviewer\start.ps1
```

Keep the terminal running and open **http://127.0.0.1:8765**. Stop with Ctrl+C. If the port is occupied, stop only your old instance or append `--port 8768` and open the matching URL. The server binds exclusively to `127.0.0.1`; it never binds to the network.

Running the command again no longer raises WinError 10048. It first checks a session-free health endpoint and a hashed workspace identity. A verified instance from this same folder is reused and its exact URL is printed; no second server is started. An occupied/unverifiable port is left alone and the launcher tries up to five loopback ports, printing the selected URL. No process is killed automatically. An older server without the health protocol is conservatively treated as unverified, even if it looks similar.

**Existing instances keep their original code/environment.** Setting a new key or model in a different terminal does not update an already-running server. Use Ctrl+C in its original terminal and start again, or explicitly start on a different port such as `--port 8766`. Read the URL printed by the launcher rather than assuming 8765.

**Do not use Go Live.** It serves static files, not Python or the interview API. The repository root is not a static website entry point. Direct/static opening shows startup instructions, not a pretend working interview.

Inspect local changes before pulling. If Git refuses a fast-forward, coordinate with the owner of those changes; do not use reset/clean to discard them. Source changes must first be reviewed, committed and published to the branch your colleague pulls. This work does not perform commit/push. The currently untracked frontend cannot arrive via GitHub until its source is published.

Setup creates private `runtime/`, `models/` and `cache/` directories, installs the pinned package lock and downloads/verifies the original BAAI model. These generated directories stay out of Git. The first semantic index build takes several minutes; dataset practice works during warm-up. Installation/startup paths resolve from the scripts, not a developer username.

## Configure Groq without sharing or saving your key

The server reads **OPENAI_API_KEY**, **OPENAI_BASE_URL** and **OPENAI_MODEL**, matching the existing repository convention. Do not send a key in chat, put it in JavaScript, save it in a file, or echo it. If a key has been disclosed, revoke it in Groq and enter a replacement locally.

In the same PowerShell terminal, use masked input:

```powershell
$env:OPENAI_BASE_URL = 'https://api.groq.com/openai/v1'
$env:OPENAI_MODEL = 'openai/gpt-oss-20b'
$env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new('', (Read-Host 'Groq API key (hidden)' -AsSecureString)).Password
$env:INTERVIEW_AI_ENABLED = '1'
$env:INTERVIEW_AI_MAX_REQUESTS = '12'
powershell -NoProfile -ExecutionPolicy Bypass -File .\local_interviewer\start.ps1
```

Choose a model your Groq account supports. The endpoint is documented by [Groq's OpenAI compatibility guide](https://console.groq.com/docs/openai); GPT-OSS requests use `reasoning_effort: low` per the project's quota discipline and [Groq's reasoning documentation](https://console.groq.com/docs/reasoning). No model/endpoint is silently selected by the server. [.env.example](local_interviewer/.env.example) documents names/nonsecret examples only; the application does **not** load credential files.

The request cap covers **all generation and assessment calls across all sessions in this server process**, including failed calls. A five-main-question AI interview can require five generation calls plus up to six assessment calls if its one optional follow-up is answered. Finishing/reviewing does not make extra calls. Calls are serialized, bounded and never retried automatically. Per-day quota exhaustion or authentication failure stops further AI calls. Do not restart merely to bypass the cap or assume the daily quota reset. Check your account's budget/headroom first.

To check Groq separately, without starting a server, run this from the same configured terminal:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\local_interviewer\start.ps1 --check-ai
```

It prints **presence flags only**, never a key/value. If settings are missing or AI is disabled, no provider request is sent. If all settings are valid, it allows **one completion only**, capped at 256 output tokens, without retries or a printed provider response. A successful small completion is not proof of daily quota headroom. Authentication/quota failures stop the check; do not repeatedly probe. This command does not reconfigure an existing server.

## How the interview works

1. Choose the actual specialty, question source, count and difficulty plan. **Balanced** rotates available Easy/Medium/Hard questions and varies detected topics. A fixed level intentionally stays at that level.
2. Dataset selection rejects exact and close lexical repeats, and uses cached BGE vectors for semantic screening when available. Topic labels are heuristic, derived from question text. If too few sufficiently distinct questions remain, choose fewer questions or Balanced difficulty; the app never pads with duplicates.
3. AI question generation sends the specialty, actual difficulty, target-topic keywords and session question list to Groq. English/length/schema, requested subject/topic, vocabulary grounding and duplication checks run before display. If generation fails, an eligible dataset question is shown with **Dataset fallback** and its reason. This is not an AI-authored question presented under a false label.
4. **Enable AI assessment** is separate consent. Otherwise answers receive only offline text observations and reference comparison, not correctness grades. Provider credentials never reach the browser.
5. Assessment judges correctness, reasoning and question coverage, with quoted evidence and reasons. It accepts valid alternative answers and treats stored references as fallible context, not ground truth. It does not use word overlap or embedding similarity for grading.
6. At most **one optional follow-up per interview** may be added, grounded in an exact excerpt and a specific technical point from the user's answer. It cannot recurse or repeat a session question. Answer it or use **Skip optional follow-up**; skipping makes no assessment call.
7. Finish to see per-answer feedback, correct/incorrect/missing concepts, a validated improved candidate answer, overall/topic scores with coverage, and study actions tied to observed gaps. Errors, disabled assessment, low confidence and skipped answers never become invented scores. Skips are reported separately.

## Reference and privacy limitations

Some corpus answers are generic, reused or incorrect. The app flags shared/weakly grounded references and displays them collapsed as **unverified study material**. It does not rewrite the dataset or label it verified. AI-improved answers are also explicitly unverified drafts. Without successful AI assessment there is no fabricated improved answer or personalized evaluation.

The interface, question generation, errors and reports are English. Original user-entered text/evidence is preserved rather than falsely translated. Non-English dataset questions/references are excluded from the English display where detected.

Answers live in isolated in-memory sessions only, expire after one hour of inactivity, and disappear on server restart. No database/history/accounts/analytics are added. Explicit AI sessions transmit only the relevant question, answer, optional reference and parent context to the configured provider. No arbitrary files, code execution or unrelated repository data are sent.

## Verify changes without spending Groq credit

```powershell
.\local_interviewer\runtime\python\python.exe -B -m pytest tests local_interviewer/tests -q -p no:cacheprovider --basetemp=local_interviewer/cache/pytest-manual
.\local_interviewer\runtime\python\python.exe -B .\local_interviewer\check.py audit
.\local_interviewer\runtime\python\python.exe -B .\local_interviewer\check.py clean
.\local_interviewer\runtime\python\python.exe -B .\local_interviewer\check.py freshness
powershell -NoProfile -ExecutionPolicy Bypass -File .\local_interviewer\verify_integrity.ps1 -AllowReadmeChange
```

Tests disable live AI and use a **test-only localhost provider** to exercise actual HTTP generation, assessment, fallback, evidence validation, request budgets, daily STOP, answer saving, follow-up skipping and final aggregation. The two original CLI index tests skip without the original ignored cache; the frontend's isolated real ONNX tests still run after setup. Mock success is not evidence of real Groq authentication or grading quality.

See [the implementation report](local_interviewer/ENGLISH_GROQ.md) and [architecture/security guide](local_interviewer/README.md). This is a loopback development server, not public production hosting. The existing private CPython runtime remains pinned to 3.12.8; package scans do not audit its patch security, Windows or model binaries. Maintain/update the isolated runtime and conduct a production security review before any future deployment.
