# Local delivery report

## Outcome

Interview Studio runs at **http://127.0.0.1:8765** on branch `feature/local-ai-interviewer-ui`. All implementation, installation, generated model/cache data, tests, and evidence are confined to this new directory. The original repository was not cloned again. No commit, push, PR, migration, external publication, or paid API call was performed.

See [README.md](README.md) for the architecture, complete source/evidence inventory, exact installation/startup/verification commands, UI customization, privacy, and troubleshooting.

## Acceptance and actual integration

| Requirement | Result |
|---|---|
| Professional frontend | Responsive landing, configuration, practice, review, semantic library; local assets only |
| Actual project integration | Original dataset loader, BGE tokenizer/ONNX inference, index builder, search, filters and confidence rule |
| Original logic protected | No source, prompt, provider, dataset, workbook, dependency manifest, README or configuration edits |
| Localhost only | OS socket listing observed `127.0.0.1:8765 LISTENING`; no public listener |
| Original-file integrity | 75 original files hashed before implementation; all hashes match after testing; no added files outside new directory |
| Credentials/privacy | No API key needed, read or exposed; answers stay in ephemeral local process memory |
| Backend truthfulness | No evaluator exists in original project; no invented grading, performance feedback, or fake follow-ups |
| Dependencies | Isolated portable Python; exact package lock; no frontend packages; no VS Code extensions installed |
| Git | New feature branch; original tracked working tree remains unchanged; only the new directory is untracked |

## Verified tests

| Check | Observed outcome |
|---|---|
| Original suite | 186 passed, 2 skipped (original cache-dependent CLI tests) |
| New API/security suite | 21 passed, using original real dataset |
| New real semantic suite | 2 passed; adapter output equals original engine search output; inference busy guard |
| Combined suite | 209 passed, 2 skipped |
| Original dataset audit | PASS; no blockers; all 138 subject/difficulty cells covered |
| Original cleaner, dry run | 0 typography issues; 3 pre-existing proposed cleanup rows; not applied |
| Original freshness gate | Workbook, provenance and recorded index fingerprint all PASS |
| Python syntax | New backend/tests parsed successfully |
| Dependency advisories | No known vulnerabilities after isolated pytest upgrade from 9.0.1 to 9.0.3; machine-readable package scan saved |
| Desktop browser | Landing/configuration, real question, answer submission, reference, completion/review, semantic search all exercised |
| Text injection check | Submitted `<img src=x onerror=alert(1)>` rendered literally; no image element created |
| Mobile browser | 390px emulated viewport: overview, configuration, practice and results fit without horizontal overflow |
| Local semantic query | `Java inheritance`, Java/Easy: 5 real results; first was “Explain the concept of inheritance in Java.”, cosine 0.859 |
| Integrity | SHA-256 verification matches all 75 originals and checks for additions outside the allowed directory |

API tests cover invalid subject/difficulty/count, JSON/body/content-type limits, path traversal attempts, Host/Origin/CSRF/Fetch Metadata protections, expired/isolated sessions, duplicate submissions, stale run IDs, rate limiting, security headers, reference fidelity, and reset. No external AI endpoint was tested or called.

## Limits and unresolved risks

- The original corpus includes duplicated reference answers and known correctness limitations. No original data was repaired. The cleaner's three proposals are pre-existing quality debt, not introduced modifications.
- The implementation offers self-guided practice/reference comparison, not live LLM interviewing or automated evaluation. Question selection is real corpus sampling, not new LLM generation. History and unsupported configuration are omitted.
- Package scanning is an advisory check of installed Python distributions, not proof of complete security. CPython 3.12.8, the OS, browser and model binary were not independently vulnerability-audited. Runtime patch maintenance remains necessary.
- Only the available integrated Chromium browser was exercised; Firefox, Safari, physical mobile devices, screen readers and comprehensive accessibility auditing were not tested. No separate TypeScript type-check or framework build exists because this is plain JavaScript. No standalone lint tool was installed; Python syntax, tests and real browser execution were used.
- The server is for loopback development only. It has no identity system or TLS; local processes and the user's OS account are trusted. Global rate limits are not multi-user tenancy. A 30-second browser timeout does not forcibly stop CPU inference.
- Model setup downloads the official float32 export for the same BAAI model because the original quantized cache was absent. Exact equality to the unavailable historical quantized artifact cannot be asserted. Equality with the unchanged engine using the installed model was tested.
- First indexing takes several minutes; caches and runtime are intentionally ignored, so a fresh checkout requires setup and a first build. Submitted answers expire with the in-memory session; drafts are not saved.

The application was not represented as production-ready, completely secure, or exhaustively tested. Future deployment and engine capabilities require separate authorization and review.
