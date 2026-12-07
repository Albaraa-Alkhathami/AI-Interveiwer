# Startup conflict and separate Groq verification

## Actual diagnosis

AGENTS.md, the current startup/server implementation and Git changes were inspected before edits. Existing local work was preserved; [before-startup-fix.json](reports/before-startup-fix.json) records its baseline. No reset, clean, commit or push was performed.

The default address is **127.0.0.1:8765**. The PowerShell script contains exactly one Python invocation; server.py has one main entry point and no development reloader. It does not start the application twice internally.

No application listener was present at the beginning of this inspection. A known project instance was started, and a second invocation of the old launcher reproduced **WinError 10048** while the first held 8765. The original startup path let the bind exception escape as a traceback. The port owner was verified against the private Python executable under this repository; an unrelated Python process was left untouched.

## Implemented behavior

- [startup.py](backend/startup.py) probes a session-free health endpoint, checking application ID, port and a SHA-256 workspace identity. It does not expose the absolute directory or use credentials.
- A verified instance from the same checkout is reused and its exact URL is printed. No second server is started.
- A busy/unavailable/unverifiable port is not taken over. Up to five loopback ports are tried and the actual selected URL is printed. No program is stopped automatically.
- Different checkouts, non-HTTP listeners and unrelated services are not treated as this instance. A legacy version without health support is conservatively unverified.
- Bind-race errors and exhausted alternatives produce an understandable message instead of the original 10048 traceback. Exclusive loopback binding remains enforced.
- Existing code/environment settings remain those of the original server process. A new terminal/key does not reconfigure a reused instance. Restart deliberately in the original terminal or use a different port.

The only process terminations during verification were project instances created for this test, after checking their PIDs/private Python executable. No unrelated program was terminated.

## Correct commands

From the repository root in a VS Code PowerShell terminal:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\local_interviewer\start.ps1
```

Open the printed URL, normally **http://127.0.0.1:8765**. Go Live is not the application runner. For an explicit alternate port:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\local_interviewer\start.ps1 --port 8766
```

Do not kill every Python process to free a port. The launcher avoids that entirely.

## Separate Groq result — one real request only

The starting process environment had **OPENAI_API_KEY present**, **OPENAI_BASE_URL missing**, **OPENAI_MODEL missing**, and **INTERVIEW_AI_ENABLED disabled**. Only presence flags were inspected/displayed, never the key or its value. The --check-ai command correctly refused to send a provider request with those incomplete settings.

To verify the actual UI path separately, a temporary server used the nonsecret endpoint/model already documented by this project (Groq's OpenAI-compatible endpoint and openai/gpt-oss-20b), the existing environment credential, AI enabled, and a strict process allowance of **one request**. These settings applied only to that temporary process, not the machine's persistent environment.

In the browser: Java / Easy / one question / AI generated questions / assessment off -> Generate AI question & start. The real provider request returned an **authentication/authorization failure**. The UI displayed that reason, clearly labelled the replacement question **Dataset fallback**, and the service entered STOP with zero allowance remaining. No retry or assessment request was made. No key/provider response body was copied into files, commands or logs.

Therefore **successful live Groq question generation is not verified**. The transport/reading of server configuration and button handling were exercised, but the environment credential was not accepted/authorized for this request. Use a valid authorized Groq key and set all three variables plus the enable flag in the same terminal, as documented in the [root README](../README.md). Do not send a key in chat. Existing servers must be deliberately restarted or started on another port to inherit changed settings.

## Optional bounded check command

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\local_interviewer\start.ps1 --check-ai
```

[ai_diagnostics.py](backend/ai_diagnostics.py) prints configuration-presence flags only. Missing/disabled settings result in no request. Fully configured settings allow at most one small JSON completion, capped at 256 output tokens, without retries or a printed response. A successful small completion proves only that completion/authentication, not daily budget headroom. Authentication/daily-limit failures must not be repeatedly probed. This command does not start or reconfigure a web server.

## Verification evidence

| Check | Observed result |
|---|---|
| Old startup invoked twice | 10048 reproduced; one verified project listener held 8765 |
| New command invoked twice on the final server | Both commands returned the same 8765 URL, no traceback, no second server |
| Unverified/legacy occupied 8765 with verified new instance on 8766 | Launcher left 8765 alone and reused the verified 8766 instance |
| Foreign-service integration test | Another loopback service stayed running while the application selected an alternative port |
| Another checkout identity | Not reused; another port selected |
| Exhausted alternatives | Bounded attempts and clear error, no process termination |
| Health | Minimal JSON, no session creation/cookie, no key/path/config values |
| Real Groq UI request | Exactly one; authentication/authorization failure shown, labelled fallback and STOP, no retry |
| Final local browser workflow | Original dataset question displayed, answer saved, final report rendered |
| Full tests | **264 passed, 2 skipped**, [pytest-startup-fix.txt](reports/pytest-startup-fix.txt) |

The skips are the original CLI tests needing their original ignored cache; the separate real isolated ONNX tests run. New tests cover instance reuse, non-interference with foreign services, wrong workspace, bounded fallback, hidden configuration flags, a single capped diagnostic request, invalid completion/no retry and environment loading. Unit diagnostics use dummy fixtures, not real account requests.

## Changed files

Modified: [server.py](backend/server.py), [start.ps1](start.ps1), [root README](../README.md), [local README](README.md), [test_api.py](tests/test_api.py).

Added: [startup.py](backend/startup.py), [ai_diagnostics.py](backend/ai_diagnostics.py), [test_startup.py](tests/test_startup.py), [test_ai_diagnostics.py](tests/test_ai_diagnostics.py), this report and startup verification evidence. Original data, model/search/generation logic and existing teammate changes outside this scope were not rewritten.
