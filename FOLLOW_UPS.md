# Follow-ups — ranked work queue

Created 1 December 2026 from a review of the whole conversation and a read-only
measurement pass over the 23,513-row file. The ranking is by value to the
deliverable, not by what was already planned; the two known generation pools
(831 shared-answer rows, 789 boilerplate answers) stay top of the *execution*
queue but are not listed as ideas.

Status values: `queued`, `in progress`, `blocked on <x>`, `done`, `dropped`.

| # | Follow-up | Why it matters | Cost | Status |
|---:|---|---|---|---|
| 1 | Subject-label accuracy audit + relabel | `subject` is the brief's filter and the unit of the 138/138 coverage claim; a mislabeled row is unreachable for the reader who wants it | Local embeddings, no API spend; one index rebuild after relabels | done (38 rows; language-subject confusion still unaudited) |
| 2 | Answer-correctness sample (≈200 rows, rubric) | Every guard checks style and lexicon; nobody has measured whether the answers are *right* | 200 judged rows | done — 200 rows graded (seed 7, pilot excluded): 43.0% correct-or-generic, 32.5% strictly correct, 45.5% wrong; 91 of the 91 wrong rows are 50 off-topic + 40 boilerplate + 1 fabricated, only 5 in 200 make a false technical claim. Rubric at `CORRECTNESS_RUBRIC.md`, grades at `correctness_grades_200.csv`. Needs a human spot-check of 10 rows before the figure is quoted |
| 3 | Question↔answer alignment scan | 831 shared answers are the visible wrong-question symptom; semantically unrelated pairs are the hidden version | Local embeddings, ~free | done — `audit_alignment.py --exclude-boilerplate --exclude-family 200 --embed 600` embedded the worst 600 of the 2,539 rows left once the 789-row boilerplate pool and 20,185 rows in opening-template families were removed. **No mismatch was found in what was read, which is weaker than none existing**: the worst 45 of those 600 pairs (7.5% of the embedded tail, 1.8% of the 2,539 rows tested, 0.19% of the file) are either filler or do answer their question, and the lowest cosine (0.348) belongs to a template. The other 555 embedded pairs and the 1,939 rows that were never embedded went unread, and the 20,185 rows dropped as opening-template families were never tested semantically at all, so the finding bounds the defect to "not visible in the 1.8% inspected". The shared-answer symptom is the same filler: of the 19,510 question pairs inside the 136 groups, 92.7% score below 0.7 cosine, so one template is reused across unrelated questions rather than near-duplicate questions. Two things the scan did surface are new work: 765 rows of subject-named template variants that slip past both the 80-character and 200-row filters (item 13), and contradictory persona facts (item 15) |
| 4 | Retrieval evaluation + "no confident match" state | The prototype's only value claim is unmeasured, and it always returns k answers even when nothing fits | 150–200 pooled queries | done — `evaluate_retrieval.py` over 150 labelled queries (`retrieval_queries.csv`): exact-question text returns its own row 60/60 (MRR 1.000, a wiring check); natural phrasings return the expected subject only 22/50 (44%), and 31/50 (62%) return a topically relevant row once the 9 misses that land under another subject label are counted; 19/50 (38%) return something that does not answer. The 40 out-of-scope queries score 0.427-0.667, overlapping real queries, so `search_app.py` now refuses below `NO_MATCH_THRESHOLD = 0.60` (`--min-score` to change, 0 to disable): 94% of natural queries still answered, 92% of out-of-scope refused |
| 5 | CI: tests, audit, workbook freshness, index fingerprint | This session kept finding stale-workbook, stale-index and doc-drift bugs that a workflow catches on push | Hours, no tokens | done - `.github/workflows/ci.yml` (push to `main`, PRs, manual): `pytest tests`, `audit_dataset.py`, then `check_freshness.py`, which compares the All Questions sheet of the committed `final_dataset.xlsx` with the rows `build_final_workbook.prepare()` produces now and the dataset fingerprint with the new committed `index_fingerprint.txt`. Tests 137 -> 142 (5 for the gate). Limits: the workflow has not run on GitHub yet, and a clean clone cannot run the two end-to-end CLI query tests or inspect a `.npy`, so the index check verifies the record, not a vector file |
| 6 | Provenance sidecar + data card + release assets | Rows carry no model, date, run or prompt version; the repo grew ~240 MB because a 60 MB CSV is committed per version | A sidecar CSV, a data card, a GitHub release | done - `dataset_provenance.csv` attributes 23,193 of 23,513 questions and 437 answers to committed files; the other 23,076 answers are `unknown` because no run wrote a per-row record at the time, and the card says so rather than guessing. `DATA_CARD.md` carries the measured composition and the 43.0%/45.5% correctness sample. `make_release.py` builds `dist/` zip + sha256 behind the freshness gate; **nothing is published** - the release needs the owner's `gh release create` |
| 7 | Semantic duplication below the 0.98 star rule | `DATA_LIMITATIONS.md` admits it is not measured exhaustively; reviewers will ask how independent the samples are | Local embeddings + a written threshold policy | done - `measure_semantic_duplication.py` uses the cached vectors: **0** question pairs at 0.98 (closest 0.97999; `dedupe_answers.py` agrees, 0 deletable), 181 pairs / **138** deletable at 0.95, 6,109 / **1,926** at 0.90, 479,443 / **15,465** at 0.80 where union-find chains 19,093 rows into one group. Reading the closest 0.95-0.98 pairs separates rewording ("Could you tell me...") from different questions in one frame ("Why is TameMini-GS important?" vs "What was your role in TameMini-GS?"), so the written policy merges at 0.98, reviews at 0.95 and keeps generation's 0.90 rejection. §11 rewritten with the table and policy; the stale "13 further deletable rows" claim corrected to 0. **Then the 138 rows were read in full on 5 December**: 82 were the same question and were deleted, 56 were different and stayed (`semantic_duplicates_095.csv`). Re-measured on the 23,431-row file: 0 pairs at 0.98, 83 / **56** at 0.95, 5,861 / **1,849** at 0.90, 476,583 / **15,385** at 0.80. The 0.95 policy row is now "verified", not "review" |
| 8 | Thin-subject decision: merge or generate | 9 subjects / 137 rows still carry the limited-data flag; blocks any "complete" claim | ~100 generated questions, or a relabel | done — owner chose generation: 59 net rows from 20 calls lifted all nine to 20, `data_flag` empty on every row, the 46 subject labels unchanged |
| 9 | Restate or enforce the answer-length contract | Measured median 250 words, 58% above the documented 220-word target; every future rewrite pays ~2x the intended tokens | Doc edit | done — measured on the 23,490-row file: median 250 words (1,486 characters), mean 232, 58.0% above 220 words, 8.3% under 120. The "2x tokens" claim did not hold: rows written under the current prompt land at median 120 words (59 rows with a recorded run, max 162) and 131 words in `questions_generated.csv`, so the target was never being ignored by new work and a repair *halves* the row it replaces. The defect was that "300–2,500 characters, target 120–220 words" stated two bounds that disagree (220 words is ~1,310 characters, so the ceiling describes a 420-word answer and enforced nothing). Owner kept 120–220 words for new work: `AGENTS.md` now separates the target from the acceptance envelope, `regenerate_answers.py` carries `TARGET_WORDS` and `MIN_CHARS`/`MAX_CHARS`, and both docs say the 250-word bulk predates the target and that repairs are deliberately leaner. No prompt or `PROMPT_VERSION` change. The 440 sub-floor rows remain a separate queued rewrite |
| 10 | Quota forecaster | Real numbers exist (48 requests for 41 small rows, ~215 answers/day); converts a pool size into days | Trivial | done — `quota_forecast.py` takes pool sizes and prints calls, tokens, days and sessions: the 440 sub-floor answers are 2.0 days / 3 sessions and the 13,629 over-target rows are 63.3 days / 64 sessions. Basis all measured: 845 tokens per rewrite request (billed per call, not per accepted row), 1.10 calls per row (337 calls / 306 rows across three runs), 3.05 generated rows per call (61 from 20 calls). Generation's token cost per call was never recorded, so `--kind generate` reports calls only and leaves the day figure blank unless `--tokens-per-row` is passed; 10 tests in `tests/test_forecast.py` |
| 11 | Personal-data question cleanup | Measured at 28 rows (0.1%) — already nearly clean | Trivial | done - re-measured at 27 genuine rows on 6 December, and the drop was wrong about the shape: 15 of them are contact-form fields in Personal Information ("What is your full name?", "How can I email you?"), a subject that holds only 20 rows, so the defect covers three quarters of one subject rather than 0.1% of the file. All 15 were rewritten by hand as interview questions about handling requests for contact details, before/after in `personal_information_rewrites.csv`; the subject stays at 20 rows, coverage at 138/138, `data_flag` still empty, every replacement 120-220 words and ASCII. The index was rebuilt and both derived artefacts regenerated. Left alone on purpose: 8 Education rows on GPA / graduation year / school (the four-GPA conflict is item 15) and 4 rows that glue a salary question onto an unrelated scenario (logged below) |
| 12 | Repair the defective answers the alignment scan found | 4 answers replied as the *source chatbot*; 44 contained a literal placeholder "n"; 2 invented a different person. The widened detector found **50** rows, not the 22 first reported | 92 rewrite calls over four capped passes | done - 50 rows repaired on 1 December, then re-checked on 6 December once 76 rows had changed: 0 chatbot leaks, 0 answers naming the persona (the item 11 rewrite left no name in any answer), and **3 rows that had reintroduced the placeholder `n`**, fixed by restoring the article; `tests/test_dataset.py` now pins the pattern so it cannot return silently |
| 13 | Decide the policy for opening-template concentration | 16 openings share the first 80 characters of ~20,700 rows (88%); another 65 use an unmeasured "It is important because…" family | regeneration at scale, or document and accept | done - measured 20,525 rows (87.4%) across 14 openings, eight of them covering 2,384-2,579 rows with **2,371-2,565 distinct remainders behind each**, so the bodies differ and this is house style, not a reused answer. **Decision: accept the eight and document them.** Regenerating them is 22,578 requests / 19.1M tokens = 95.4 days, 96 sessions, to replace 86% of the file with a batch written by the same prompt, whose openings would concentrate again. **Not accepted: the 296 rows whose whole answer repeats** - 233 rows on "I would solve this by first identifying the requirements" holding 13 answers (83 identical), 63 on "It is important because" holding 13 across 14 subjects - queued as the next rewrite at 326 requests, 1.4 days, 2 sessions. Policy in `DATA_LIMITATIONS.md` section 9. Enforced: `generate_questions.py` rejects a candidate whose first 80 characters join a family of 2,000+ rows, at generation and at `--apply`, for 500 ms of Counter work per run; pinned by 3 tests |
| 14 | Review the 126 technical questions filed under Behavioral & Career | The lexical screen shows 23% of that subject is Angular/React/JavaScript/Java Q&A, so any per-subject slice or fine-tune on it measures the wrong thing | One reviewed relabel file, ~30 min, no tokens | done - the screen returns 125 candidates on the 6 December file, not 126, and all 125 were read: 57 JavaScript, 18 React, 13 Angular, 10 Java, 6 Front-end Development, 5 Vue.js, 4 Object-Oriented Programming, 4 Data Structures & Algorithms, 3 System Design, 2 SQL & Databases, 1 each Back-end Development / Cybersecurity / General Computer Science; reading the answers also caught 154 template answers naming `Career & Behavioral`, a subject that exists nowhere, which now name their own subject. `behavioral_career_relabels.csv` holds every question and both labels; Behavioral & Career falls 555 -> 430, cells stay 138/138, no subject falls under 20, row count unchanged. The index was rebuilt (subject is in the fingerprint). Only judgement call: "What is Style function?" went to React, because its answer describes a React style function taking props and a theme. It was filed as Angular on the first pass, then corrected in both the review file and the dataset, and the counts here are post-correction |
| 15 | Make the persona's self-reported facts consistent | Reading two answers meets two different candidates: seven Education rows stated a GPA in five different numbers, the same award appeared under three wordings, three capstones were described, and two answers were advice rather than first person | A hand edit of 12 answers, no tokens, plus a chosen canonical value | done - owner chose **3.8** on 6 December 2026. Measured before the edit: 7 GPA rows (3.6, 3.7 as a threshold, 3.75, 3.8, 3.9), not the queue's 10 rows and four values; award under 3 wordings across 3 rows, one of them a conference and year; 3 capstones in 3 rows; one "10 million ... per day" claim; 2 advice-voice rows. All 12 rewritten 120-220 words, ASCII, before/after in `education_persona_rewrites.csv`. Row count, coverage and `data_flag` unchanged; answers only, so no index rebuild. Remaining: the 8 Education personal-detail questions still ask for facts, and no queued item covers them |
| 16 | Five answers are written as advice to the reader, not as an answer | "Answer honestly with concrete evidence:" and "Start by profiling the data:" break the first-person voice contract, and no guard catches the imperative opener | 5 rewrites, ~5 calls, or 5 hand edits | done - the five are gone: 3 were rewritten before 6 December, and the last 2 were part of item 15's 12. Measured now: 0 rows contain either documented phrase. The item undercounted the defect, though: scanning answer openers instead of phrases found **6 more** answers in the reader's voice ("Start shallow and add depth...", "Answer with concrete scope: the problem studied", "Start by measuring where time is actually lost"), 44-61 words each except one at 150. All 6 rewritten in first person, 130-180 words, before/after in `advice_voice_rewrites.csv`, and `test_no_answer_opens_with_instruction_to_the_reader` now fails if an answer opens with an imperative ("You should hire me because..." is exempt: it answers its question). Left alone: 355 answers open with "A good answer should address the requirements...", which is the boilerplate pool in section 11, not a voice defect |
| 17 | Re-measure the `DATA_LIMITATIONS.md` snapshot table | The card work found its difficulty row off by 22 rows (8,513/7,891/7,131 quoted, 8,508/7,876/7,129 measured) and its minimum answer length stale (32 characters quoted, 103 measured); stale figures there are treated as bugs | One audit pass over §1 plus the narrative figures in §7 | done - §1 and §7 re-measured on the 5 December file (23,431 rows, 8,464/7,844/7,123, minimum answer 106 characters); §3's General Computer Science row now matches the audit instead of quoting 12 |

## Evidence behind the ranking (measured 1 December 2026)

- **Subject labels:** 18 questions naming Redux, RxJS or `connect` sit under
  *Behavioral & Career*. At least two more Vue questions carry no framework name
  and are filed under soft subjects anyway ("How do you use for directive with a
  range?" → Behavioral & Career; "How to use model directive with two way
  computed property?" → Machine Learning), so a keyword scan undercounts and the
  detector has to be embedding-based.
- **Length:** median 250 words, mean 232, and 13,645 rows (58.0%) exceed the
  220-word target in the style contract — read in item 9: the target stays at 120–220 words for
  new work, the 300–2,500 character window is documented as an acceptance envelope rather than
  the target, and the long bulk is accepted as older than the target, not a defect.
- **Personal-data questions:** 28 rows (0.1%), mostly Education and Personal
  Information. Too small to be a work item, so #11 is logged as dropped rather
  than deleted from the list.
- **Answer correctness:** no measurement exists at all — not small, absent.

## Log

### 6 Dec 2026 — item 16 done: the advice-voice answers, six more than the item knew about

The item was scoped to five answers and two documented phrases. Checked against the file: **0 rows
contain either phrase** - three were rewritten before 6 December, and the last two ("Answer honestly
with concrete evidence:", "Start by profiling the data:") were among item 15's twelve. So the item
as written is closed, but it undercounted the defect.

The phrase list only matched sentences it already knew. Scanning the **first word** of every answer
instead found **six** more in the reader's voice: two Deep Learning answers ("Start shallow and add
depth only while validation performance improves", "Answer with concrete scope: the problem
studied"), a Statistics answer on spurious correlation, the subway-efficiency prompt, the
travelling-salesman prompt, and the AdTech CI/CD scenario. Five were 44-61 words, so they also missed
the length contract. All six are now first person at 130-180 words; before/after in
`advice_voice_rewrites.csv`.

A seventh match, "You should hire me because I combine...", is left alone: it answers "Why should we
hire you?" in the candidate's voice rather than instructing anyone.

**Guard.** `test_no_answer_opens_with_instruction_to_the_reader` rejects an answer whose first word
is an imperative of the instruction family (answer, start, begin, focus, consider, avoid, remember,
make sure, keep in mind). It is a weaker guard than "no advice anywhere", but it is the generalisation
that would have caught all six, and it costs one regex per row.

**Deliberately not touched:** 355 answers open with "A good answer should address the requirements,
explain the relevant ... concepts, and justify the chosen approach." That is template boilerplate
(the pool in `DATA_LIMITATIONS.md` section 11), scheduled for the quota-bound regeneration, not a
hand-edit target. Flagging it here so the two defects are not confused again.

### 6 Dec 2026 — item 15 done: one canonical GPA (3.8), one award, one capstone, one voice

The queue said "ten Education rows ... four different values"; the file said otherwise. Measured
before any edit: **seven** Education rows state a GPA, in **five** numbers (3.6/4.0, "above the 3.7
threshold", 3.75, 3.8, 3.9), and two more rows repeat the same invented award verbatim. Reading the
whole group found more than the item named: three different capstone projects across three answers
("machine learning with embedded systems", "a real-time recommendation engine that processed 10
million user interactions per day", "a scalable microservices platform for edge devices"), and a
third award row in Behavioral & Career naming a conference and year. Two answers were also written
as advice to the reader ("Start by profiling the data:") rather than in the candidate's voice.

**The choice.** The owner picked **3.8** over 3.75, 3.9 and 3.6 after the trade-off table. It was
already what four of seven rows asserted, and it needs the fewest rewrites while staying clear of a
perfect average.

**What changed, 12 answers.** Seven GPA rows now all state 3.8 (the standing row keeps its course
scores of 4.0, 3.8 and 3.9, which are per-course figures and reconcile with a 3.8 cumulative). The
award has one name in three rows and no venue or date. The capstone is one project, described
without a metric. The two advice-voice answers are now first person. Every one is 120-220 words,
ASCII, and ends with terminal punctuation; `audit_dataset.py` PASS, `clean_answers.py` finds nothing
to clean. Row count 23,490, coverage 138/138 and `data_flag` are unchanged, and because only answers
moved the embedding index stays valid.

**Not touched, deliberately.** The two graduation answers still say spring/June 2025 while calling
the speaker a third-year student. That is internally consistent and rewriting the dates would mean
inventing new ones; the stale-year reading is a content decision, not a fact conflict. The eight
Education questions that ask for GPA, graduation year or school still ask, which is item 16.

### 6 Dec 2026 — item 14 done: the 125 technical rows under Behavioral & Career read and moved

The queue said 126; the lexical screen returns **125** on the current file, because four rows were
repaired on 3 December after that count was taken. All 125 were read in full rather than sampled,
and every one is a technical question with no behavioural content: Angular component and module
questions, React lifecycle/state/Redux questions, Vue registration and directive questions, a long
JavaScript block (arrays, strings, objects, promises, prototypes), Java strings/threads/exceptions
generics, and a handful of system-design and web-platform questions.

**Where they went.** 57 JavaScript, 18 React, 13 Angular, 10 Java, 6 Front-end Development, 5
Vue.js, 4 Object-Oriented Programming, 4 Data Structures & Algorithms, 3 System Design, 2 SQL &
Databases, and one each to Back-end Development ("What is a session in web development?"),
Cybersecurity (session fixation) and General Computer Science (TCP). Behavioral & Career falls
**555 -> 430**; JavaScript 337 -> 394, React 253 -> 271, Angular 179 -> 192, Java 421 -> 431.

**One judgement call and how it was settled.** "What is Style function?" is ambiguous alone; I
first filed it as Angular, next to the other Angular component questions. Its answer settles it
- "In my work with React I use a style function... the function receives the component's props and
a theme object" - so it went to React. That reversed one label after the pass had applied; the
review file and the dataset were both corrected, and the counts above are post-correction.

**What the answers revealed.** Reading the answers for the five uncertain rows turned up a defect
the relabel would have made worse: 154 template answers say "can be understood as a core concept in
Career & Behavioral", a subject name that appears in no subject column. 79 of them were in the rows
this pass moved, so they would have named a subject they are no longer in. All 154 were rewritten to
name their own subject (`career_behavioral_answer_fixes.csv`: question, subject, old, new); the
111 that remain *Behavioral & Career* just gained the correct name. 190 further behavioral answers
use lower-case "career & behavioral" as ordinary prose and were left alone. This does not make the
template good - those answers are 61-80 words and remain in the 781-row boilerplate pool listed in
`DATA_LIMITATIONS.md` section 11.

**Verification.** The applier refuses a file that moves an unknown subject, matches a question
more than once, or would empty a subject x difficulty cell, so the dry run is the check that
matters: 125 moves, 138/138 cells, no subject under 20, row count unchanged at 23,490. The index
was rebuilt because the fingerprint hashes subject and question together; workbook and provenance
sidecar were regenerated to match.

**What this does not fix.** The screen is lexical, so a technical row that also mentions a soft
marker was never flagged and is still in the subject. Language-vs-language confusion (Java vs
JavaScript vs C++) remains unmeasured, as the item-3 log recorded. Both are now stated in
`DATA_LIMITATIONS.md` section 7 instead of the old "126 unreviewed" line.

### 6 Dec 2026 — item 13 done: the eight dominant openings accepted, the 296 duplicated rows queued

The queue asked for a policy on 16 openings sharing the first 80 characters of about 20,700 rows.
Measured on the current file: **20,525 rows (87.4%)** share their first 80 characters with another
row, across 14 openings of 50 or more rows. Eight openings cover 2,384-2,579 rows each; the rest
are 233, 102, 83, 64, 52 and 52 rows.

**Decision: accept the eight dominant openings and do not regenerate them.** The cost settles it.
20,127 rows is 22,578 requests and 19.1M tokens, which is **95.4 days or 96 sessions** of the free
tier at the measured 215 rows a day. Spending 96 sessions to replace 86% of the file would also
discard what the file is used for - the provenance sidecar, the 138/138 coverage claim, the
style consistency - and the replacement would be written by the same prompt, so its openings would
concentrate again under the same mechanism. The measurement that makes this a style defect rather
than a correctness one: the bodies differ. The largest opening has 2,565 distinct remainders behind
2,579 rows, and the smallest of the eight has 2,371 behind 2,384.

**Not accepted: the part whose bodies do not differ.** Two families inside that concentration are
duplicated answer text. `233 rows` open "I would solve this by first identifying the requirements"
and hold 13 distinct answers, 83 of them the same; `63 rows` open "It is important because" and
hold 13 distinct answers across 14 subjects. Those 296 rows get a rewrite rather than a paragraph
of disclosure: 326 requests, 1.4 days, 2 sessions. `quota_forecast.py` now lists that pool with the
other queued ones.

`DATA_LIMITATIONS.md` section 9 carries the policy, the opening counts and the cost arithmetic;
`DATA_CARD.md` says plainly that the file is not stylistically diverse. Nothing in the dataset
changed, so no rebuild was needed.

**The decision has a guard, so acceptance cannot drift into growth.** `generate_questions.py` now
computes the dominant families once per run - `dominant_openings()`, one Counter pass over the
answers, 500 ms on 23,490 rows and no API call - and rejects any candidate whose first 80
characters match a family of 2,000 or more rows, before the embedding call rather than after it.
The cutoff of 2,000 is chosen so the set is exactly the eight accepted families (2,384-2,579 rows);
the next family down is the 233-row duplicate that is queued for rewrite, and blocking that one
would reject candidates the queue is about to make moot. The same check runs in `--apply`, because
a review file written before the guard existed is otherwise a way into the dataset. Three tests
pin it: the cutoff arithmetic, a candidate rejected at generation (long enough, new question,
orthogonal to the corpus, so only the opening can reject it), and a reviewed row refused at apply
while its sibling still lands.

### 6 Dec 2026 — item 12 re-checked: three placeholders had returned, and no answer names the persona

Item 12's guarantee (0 chatbot leaks, 0 placeholders, 0 foreign names) was measured on the file as
it stood on 1 December. Since then 61 generated rows and the 15 hand rewrites of item 11 changed
the file, so the guarantee was re-tested rather than assumed. Two of the three classes held: no
answer answers as the source chatbot, and no answer states a full name. The third had regressed in
**three rows**, all on the same broken template that item 12 was meant to have cleared:
"With n improved system on the line" (FinTech), "With n interactive simulation on the line"
(Logistics & Supply Chain) and "With n existing fraud detection AI model on the line" (FoodTech).
The placeholder is the dropped article from "an", so the repair was mechanical and cost no tokens:
restore "With an", leave the rest of the answer alone, since the generic prose around it is item
13's subject.

Four other rows match "<word> n <word>" and are correct mathematics - "a network with n hidden
layers", "one of n partners", "combinations of n positions" - which is why the checkable pattern is
anchored to a sentence start ("With n X" or "owned n X") instead of to the letter on its own. That
pattern is now a test in `tests/test_dataset.py`, which failed on the three rows before the fix and
passes after it; the earlier defect survived because nothing ran the detector a second time.

**The persona is no longer named anywhere.** Item 12's fix gave the six identity rows one name,
Alex Petrov, and `DATA_CARD.md` and `DATA_LIMITATIONS.md` both said so. Item 11 then rewrote those
same rows as policy questions about handing over personal details, and their answers deliberately
state no name, so a scan now finds zero answers containing "Alex Petrov" and zero stating any other
full name. Nothing inconsistent remains, which was the point of item 12, but the documents were
claiming a name the file no longer contains. Both now say that *Alex Petrov* is the convention and
that no answer asserts it, and the property a reader can check is that no second name appears.

Result: 3 answers repaired, workbook and provenance sidecar regenerated, audit PASS, cleaner 0 to
clean, 183 tests pass, freshness PASS on all three artefacts. The index fingerprint is unchanged,
as it should be for an answer-only edit.

### 6 Dec 2026 — item 11 done: the contact-form block replaced, and the drop's premise corrected

Item 11 was marked dropped on a 28-row measurement, on the reasoning that 0.1% of the file is not
a project. Re-measured on the 23,490-row file the count holds (27 genuine rows, 32 before the five
keyword false positives are read), but the distribution is the opposite of spread out: 15 of them
are the contact-form fields that make up three quarters of the Personal Information subject. Their
answers are also internally inconsistent, giving `john.doe@email.com` in one row, `john.doe@example.com`
in two others, `interview@example.com` in a fourth and `(555) 123-4567` three times, so a reader
comparing answers meets several different candidates. The subject had no room to lose the rows: at
20 questions it sits exactly on the floor item 8 spent 20 generation calls establishing, and
deletion would have re-broken the "no subject under 20" claim.

**What was done.** All 15 questions and answers were replaced by hand, in the subject and at Easy
difficulty, with interview questions about the same territory: what to disclose to a recruiter, how
to correct a mispronounced name, which address to hand an employer, what to do when an unknown
number calls mid-meeting. Each answer is 120-220 words, first person, plain ASCII prose, with no
figures or company names, and no invented contact details. `personal_information_rewrites.csv`
records every before-and-after pair; a throwaway applier refused any row whose old question did not
match exactly once inside Personal Information, so no other subject could be touched.

**What it cost.** A question edit invalidates the embedding cache, so the index was rebuilt, and
both derived artefacts were regenerated: `final_dataset.xlsx` and `dataset_provenance.csv`. The
provenance shift is the visible one: all 15 old questions came from `huy_interview_dataset`, so that
origin falls from 151 to 136 rows and `unknown` rises from 377 to 392. Nothing else moved - every
figure in `DATA_LIMITATIONS.md` section 1 is unchanged to the digit it is quoted at (mean 1,382
characters, median 250 words, 58.0% over the target, 8.3% under it), because 15 longer-but-comparable
answers cannot shift a 23,490-row mean by a character.

**Left for the owner.** Four questions glue a salary expectation onto an unrelated scenario ("Given
that our drone firm is about to release a new line of consumer drones ... What would be your salary
expectations and strategies to ensure an effective collaboration"). That is a generation defect, not
a privacy one, and it is not fixed here. The eight Education rows asking for GPA, graduation year or
school are legitimate interview questions; making their answers agree is item 15.

**Duplicate check.** Fifteen new questions in one subject could have added near-duplicates, so they
were measured against the cached vectors before section 11 of `DATA_LIMITATIONS.md` was re-taken.
The highest cosine between any of them and any other row is 0.8256, and no pair involving one of
them reaches 0.90, which is where `generate_questions.py` starts rejecting candidates. Their five
closest pairs are inside the subject and between different scenarios ("A recruiter asks for your
phone number in the first message" against "What do you say when a job posting asks for your phone
number in the application form", 0.8256). The file-wide bands did move, in the direction the
rewrite predicts: 0.90 falls from 5,864 pairs and 1,852 removable rows to 5,857 and 1,848, and 0.80
from 476,714 and 15,415 to 476,663 and 15,408, because the rows replaced were contact-form fields
that were near-identical to each other ("What is your full name?" against "Could you tell me your
name?"). The 0.95 band is unchanged at 83 pairs and 56 removable rows, so the pass that was read in
full on 5 December is still the same 56 candidates. `semantic_duplication.json` was regenerated on
the current file, since it still described the 23,431-row one.

### 5 Dec 2026 — item 10 done: pool size to days, from what the runs actually measured

`quota_forecast.py` takes pool sizes and prints calls, tokens, days, sessions and the request
minutes: `python quota_forecast.py` prices the two standing pools, or pass sizes directly. It
makes no API calls, so it cannot spend what it is predicting.

**The basis, every figure from a run.** 845 tokens per rewrite request (input + reasoning +
output); 1.10 calls per accepted row (337 calls for 306 accepted rows across 85/77 and 200/188 on
15 Nov and 52/41 on 1 Dec, the extra calls being guard rejections and failures); 3.05 generated
rows per call (61 rows from 20 calls on 5 Dec). Two things the measurement settled that the old
note had wrong: the 845 is per *request*, so a pool bills its rejected calls too, and pricing the
13,629 over-target rows per accepted row gives 57.6 days where per request it is 63.3 — the same
63 days the item 9 log quoted. And the documented ~215 rows a day is exactly 200,000 / (845 x
1.10), so the constant and AGENTS.md agree by construction rather than coincidence.

**What it refuses to do.** Print a day figure for generation. No run recorded a generation call's
token usage, and reusing 845 would be an estimate dressed as a measurement, so `--kind generate`
reports the measured 3.05 rows per call and leaves days blank until `--tokens-per-row` is passed.
Measuring it properly needs the `x-ratelimit-remaining-tokens` header across a whole run; a
single probe is not evidence, which AGENTS.md already warns about.

**Also worth seeing:** one day's budget is 25 minutes of requests (200,000 / 8,000), so the
13,629-row pool is 64 sessions of roughly 25 minutes of work each, spread over 64 days. The
bottleneck is the daily reset, not throughput: at 2 workers the 440-row pool's model calls take
3 minutes and its quota takes 2 days.

**Tests:** 10 in `tests/test_forecast.py`, pinning the call rounding (including the 484-request
case that floating point wanted to make 485), the 215-rows-a-day figure, the 63.3-day pool and the
blank generation cells. `AGENTS.md` gains the script's table row and a quota bullet.

### 5 Dec 2026 — item 9 done: the length contract restated, new work keeps the lean target

The measurement came first, because the item's premise was wrong. On the 23,490-row file the
median answer is 250 words (1,486 characters) and 58.0% of rows exceed 220 words, which is why the
item read as "the file ignores its own target". But the rows written under the current prompt are
short: 59 rows with a recorded run sit at a median of 120 words (max 162) and
`questions_generated.csv` at 131. The documentation was behind the corpus, not the reverse, and a
repair *halves* the row it replaces rather than doubling its tokens.

The defect was that the contract stated two bounds that cannot both be true. "300–2,500
characters, target 120–220 words" reads as one rule, and at the measured 5.95 characters per word
220 words is ~1,310 characters, not 2,500: the ceiling described a ~420-word answer, so nothing
enforced the target at all. `validate()` only ever checked the character window; the word target
was a wish held by the prompt.

**Chosen:** keep 120–220 words for new work and stop describing the acceptance window as the
target. `AGENTS.md` now gives the target (120–220 words, about 715–1,310 characters) and the
window (300–2,500 characters) as separate things, and says why the window is wider: a character
count catches an empty or unbounded draft and cannot tell 200 words from 300. The constants live in
`regenerate_answers.py` as `TARGET_WORDS` and `MIN_CHARS`/`MAX_CHARS` so the next editor sees they
are not the same rule. No prompt and no `PROMPT_VERSION` change: the words asked of the model did
not move, so no recorded run's prompt digest is invalidated.

**Bulk versus new rows.** Enforcing 220 words on the file was rejected again: about 13,600
rewrites is 63 days of the free tier at ~215 answers a day, and a long answer is not a wrong one.
`AGENTS.md`, `DATA_LIMITATIONS.md` §1 and `DATA_CARD.md` now state that the 250-word median
predates the target and that rows written or repaired from now on are deliberately shorter than
their neighbours. The 440 rows (1.9%) under the 300-character floor stay queued as a quality
rewrite: they are also the rows `validate()` would reject today, which is a separate problem from
the target.

### 5 Dec 2026 — item 8 done: nine thin subjects lifted to 20, nothing merged

The choice was merge or generate, and it was measured before it was put. Merging the nine into
parent subjects would have given 38 subjects, 114/114 cells and 0 flagged rows at no token cost,
but it removes CUDA, C++, Career Goals & Motivation and English Language as filters and puts 13
contact-form rows ("What is your phone number?") inside Behavioral & Career. Generating keeps the
46 labels and the 138/138 coverage claim intact. The owner chose generation, so the file grew
rather than the labels moving.

**Run.** `generate_questions.py` per subject and difficulty, 20 API calls in total (1 pilot, 12 in
the queued pass, 4 top-ups, 3 spent refilling LLM Fine-Tuning): **72 candidates accepted by the
generator, 7 refused by it** at the
0.90 near-duplicate threshold (one of them 0.951 against "How do you manage memory transfer
between host and device"). One Version Control call returned a completion with no parsable
pairs and was simply repeated. `--count` is capped by the batch size of 5, so a deficit of 11
needs at least three invocations, not one; that is why the first pass fell short for LLM
Fine-Tuning, C++ and Version Control and needed top-ups.

**Gate.** `.qkeep/validate_thin_rows.py` re-runs the project's own guards on every candidate
before anything is merged: `regenerate_answers.is_suspicious` (invented metric or company the
question never introduced), `regenerate_answers.validate` (code fence, length, terminal
punctuation, banned phrases, duplicate answer text) and the chatter/filler/markdown patterns
from `clean_answers.py`. It normalises typographic punctuation and strips chatter first, because
**26 of the 44 first-pass candidates arrived with non-breaking hyphens or curly apostrophes** and
discarding them for a defect the cleaner already fixes would have thrown away half the run;
35 of the 60 were mechanically cleaned in total. **61 rows kept, 4 refused**: two stated a metric
or company name the question never introduced, one wrote code, one repeated an existing question.

**Result.** 23,431 -> **23,490** rows, 46 subjects, 138/138 cells, smallest cell 1, **every subject
at 20 or more** (DevOps, CUDA, Personal Information and LLM Fine-Tuning sit exactly at 20), so
`data_flag` is empty on all 23,490 rows — the column stays in the schema and now carries no
values. Answers: median 250 words (1,486 characters), min 106, max 2,268. Difficulty 8,497 Easy /
7,857 Medium / 7,136 Hard. Boilerplate 789 -> 781 and shared answer texts unchanged at 136 texts
/ 827 extra rows, so the new rows did not add to either defect. Index rebuilt (23,490 x 384),
workbook and sidecar rebuilt — answers traceable to a committed file rose 417 -> **476**, of which
59 are the new `run_log` rows — fingerprint re-recorded.

**Known imperfection in the new rows.** Roughly half open in the first person against 67.1% for the file as
a whole, because definitional questions ("Explain the concept of a memory-safe language") invite
third-person prose. Rewriting the 27 for voice would cost another ~27 calls to change a mix the
file already has, so it was accepted and recorded rather than fixed.

## Log

### 5 Dec 2026 — item 7 finished: the 138-row band read in full, 82 duplicates applied

Every row the star rule would delete at 0.95 was read, not sampled.
`measure_semantic_duplication.py --review 0.95` writes one line per candidate with both
questions in full and their cosine; a `verdict` column takes `same` or `distinct`. All 138 were
read against the row that displaces them. **82 are the same question** - "What is your phone
number?" against "What is your mobile number?", "Explain 3D Gaussian Splatting?" against "Can
you tell me what is 3D Gaussian Splatting?" - and **56 are different questions** sharing a frame
or a scenario: "What was the training speedup?" against "How did you improve the training
speed?", ConcurrentLinkedDeque against ConcurrentLinkedQueue, "difference between VueJS and
ReactJS" against "similarities between VueJS and ReactJS", and the long fraud-detection
scenarios that differ in team, deadline and conflict.

The 82 `same` rows were deleted with `dedupe_answers.py --review semantic_duplicates_095.csv
--apply`, which re-checks both question texts before deleting anything and applies the coverage
guard (nothing was protected; cells stayed 138/138). The file went 23,513 -> **23,431**.
Re-measured, 0 pairs remain at 0.98 and the 0.95 band holds exactly the 56 rows judged
distinct, so the policy row is "verified" rather than "review".

Consequences. Three more subjects fell under 20 questions (Personal Information 23 -> 17,
English Language 20 -> 19, CUDA 20 -> 19), so `data_flag` is now recomputed from the surviving
rows inside `apply_removals` and marks 9 subjects / 137 rows rather than 6 / 87. Java lost 24
rows and Education 16. The index was rebuilt (23,431 x 384), the fingerprint recorded, and the
workbook, sidecar and every count in this file, the card and `DATA_LIMITATIONS.md` re-measured.

Verified: `pytest tests -q` -> 169 passed (5 for the reviewed list, 1 for the flag rule),
`audit_dataset.py` -> PASS, `check_freshness.py` -> 3/3 PASS. Read but not re-derived: the 56
distinct verdicts are judgement calls recorded in `semantic_duplicates_095.csv`, not a
measurement.

### 4 Dec 2026 — item 7 done: semantic duplication measured, policy written

`DATA_LIMITATIONS.md` §11 said semantic duplication below 0.98 was "not measured
exhaustively". It is now measured over the whole file, not a cluster sample:
`measure_semantic_duplication.py` loads the cached question vectors (23,513 x 384) and reports,
for each threshold, how many pairs exist and how many rows the star rule would remove.

| Threshold | Pairs | Rows with a neighbour | Star rule would remove | Union-find groups |
|---|---:|---:|---:|---:|
| >= 0.98 | 0 | 0 | **0** | 0 |
| >= 0.95 | 181 | 266 | **138** | 119 (largest 12) |
| >= 0.90 | 6,109 | 3,596 | **1,926** | 775 (largest 985) |
| >= 0.80 | 479,443 | 21,034 | **15,465** | 384 (largest 19,093) |

Three readings shaped the policy. At 0.98 the file is clean: the closest pair is 0.97999 and
`dedupe_answers.py` independently reports 0 clusters, so the older "13 further deletable rows"
note described the file right after the 390-row pass and is corrected. At 0.95 the band is mixed:
most of the 181 pairs are the same question reworded, but it also holds "Why is TameMini-GS
important?" against "What was your role in TameMini-GS?" at 0.979, so automatic deletion there
would remove a distinct question. At 0.80 the measure stops describing duplication at all - the
median row's nearest neighbour is 0.857 and union-find chains 19,093 rows into one group - which is
why the policy is stated in terms of the star rule only.

The policy in §11: merge at 0.98, review the 138 rows at 0.95, treat 0.90-0.95 as related rather
than duplicate, and keep generation's 0.90 rejection because rejecting a candidate costs one call
while deleting a row costs a question. `semantic_duplication.json` holds the measurement.

Verified: `pytest tests -q` -> 163 passed (4 for the measurement's scan, star rule, union-find
and table), `audit_dataset.py` -> PASS, `check_freshness.py` -> 3/3 PASS. Not verified: the 138
rows in the 0.95 review list were sampled, not read in full.

### 4 Dec 2026 — the pipeline records what wrote each row

Provenance is no longer only documented. `run_log.py` writes `generation_runs.csv`
(`question_sha1, script, model, timestamp, prompt_version, run_id`), and both generators
append one row per answer they accept, at the moment they accept it: `regenerate_answers.py`
on `status=ok`, `generate_questions.py` on a candidate that survives the near-duplicate
check. `prompt_version` is `<script>/<n>:<digest>`, the digest covering the actual system and
user prompt text, so an edited prompt changes the version instead of reusing the old label.
`build_provenance.py` reads the log before any other source and credits those answers as
`run_log`; the sidecar stays three columns and joins on `question_sha1`. `make_release.py`
bundles the log, and the file is committed, so a clone reproduces the same sidecar.

The log is empty for the rows shipped today: the mechanism postdates them, and nothing
recorded the 23,076 answers that remain `unknown`. It covers what future runs produce, which
is the part that could still be fixed.

Three claims were corrected against the sidecar and the measurements. Answers trace
394 + 35 + 6 + 2 = **437**, not 449. The 320 unknown questions are *mostly* data-science
texts, and the PDF attribution was inferred from subject and wording, not measured. The card
no longer says every figure came from the current file: the 200-row sample and the
shared-answer-text counts are labelled as older measurements.

Verified: `pytest tests -q` -> 159 passed (10 new: 6 for the log, 2 for the sidecar's log
handling, 2 for the generators' written rows), `build_provenance.py --summary` -> 437 answers
attributed and 23,076 `unknown`, unchanged, `check_freshness.py` -> 3/3 PASS. Not verified:
no live model run was made, so the log has a header and no data rows yet.

### 4 Dec 2026 — item 6 done: provenance sidecar, data card, release packaging

The provenance sidecar is measured, not asserted. `build_provenance.py` checks every row
against the committed sources, first match wins, answers only under the same question:

| Question origin | Rows | Answer origin | Rows |
|---|---:|---|---:|
| `interview_forge_v3` | 20,444 | `interview_questions` | 394 |
| `interviews_dataset_json` | 2,044 | `generated_questions` | 35 |
| `interview_questions` | 417 | `huy_interview_dataset` | 6 |
| `huy_interview_dataset` | 184 | `answers_regenerated` | 2 |
| `generated_questions` | 104 | `unknown` | **23,076** |
| `software_questions` | 0 | | |
| `unknown` | 320 | | |

The 320 unknown questions are mostly data-science texts (Deep Learning 115, Machine
Learning 67, Statistics 44, Data Science 41, the rest across other data subjects). The PDF
lists in `datasets/archive (2).zip` are their only candidate source, but that reading comes
from subject and wording rather than a text match, so the sidecar leaves them `unknown`. It
does not parse PDFs because `pdftotext` would make the committed artifact depend on the
builder's machine. All 171 questions in `datasets/archive (1).zip!Software Questions.csv`
already appear in the other corpora, so that source attributes nothing - which is itself the
finding.

The answer column is the gap: 98.1% trace to no committed file because nothing recorded a
model, date, prompt version or run id at the time, and the per-run review CSVs were
gitignored scratch. (The generators now do write that record; see the entry above.) `--local-snapshots` uses the owner's two pre-clean copies (not shipped,
writes a gitignored `dataset_provenance.local.csv`) and takes the unattributed answers from
23,076 to 49: 21,906 to the pre-dedupe merge, 1,121 to the post-dedupe snapshot. So the
answers can be traced back to the merge; they still cannot be tied to a model or a run.

`DATA_CARD.md` follows the Datasheets sections, quoting only measured figures (23,513 rows,
8,508/7,876/7,129 by difficulty, 87 flagged rows, 136 shared answer texts / 831 rows, the
200-row 43.0% correct-or-generic / 45.5% wrong sample and its caveat). It records that no
licence accompanies the source corpora, so redistribution terms are unresolved.

Release assets: `make_release.py` refuses to package stale artefacts (it runs the same three
freshness checks as CI), then writes `dist/dataset-<rows>-<sha8>.zip` with the CSV, workbook,
sidecar, run log, card and limitations, plus a `.sha256`, and prints the `gh release create` command.
It creates no tag and uploads nothing - publishing needs the owner's authorisation.

`check_freshness.py` gained a third check (sidecar hashes in dataset order), so the sidecar
cannot go stale silently; tests 142 -> 149 (6 for the sidecar, 1 for the freshness check).
The card work also found `DATA_LIMITATIONS.md` §1 stale by 22 rows on difficulty and 71
characters on minimum answer length; the card quotes the measured values and the doc is
queued as item 17 rather than patched here.
Verified: `pytest tests -q` -> 149 passed, `check_freshness.py` -> 3/3 PASS,
`audit_dataset.py` -> PASS, `make_release.py` built the bundle. Not verified: the release
itself was not published, and the 320 questions whose only candidate source is the PDF lists stay unattributed.

### 4 Dec 2026 — item 5 done: CI gate for tests, audit and staleness

Added `.github/workflows/ci.yml` plus `check_freshness.py` and `requirements-dev.txt`. The
workflow runs the suite, `audit_dataset.py` and the freshness gate on push to `main`, on
pull requests and on demand.

The gate has two checks, each aimed at a bug this project has already shipped:

| Check | What it compares | Failure it catches |
|---|---|---|
| workbook | every row of the All Questions sheet against `build_final_workbook.prepare()`, which `main()` now also uses | a `final_dataset.xlsx` committed after the CSV moved on, so the ~10 MB workbook ships rows the dataset no longer has |
| index fingerprint | `index_fingerprint.txt` against `search_app.fingerprint()` | a question, subject or row-order edit without `search_app.py --rebuild`; the index silently returns vectors that no longer align with rows |

`build_final_workbook.load()`/`prepare()` were parameterised and `main()` now calls
`prepare()` so the sheet and the check cannot drift apart. Answer-only edits leave the
fingerprint valid (the fingerprint hashes only `subject + question`), which matches the
documented rule that they need no rebuild.

Verified locally: `python check_freshness.py` passes against the real artefacts
(23,513 workbook rows, fingerprint `b7888ec4`), `python -m pytest tests -q` -> **142 passed**.
The first clean-clone run of the gate failed at row 461 on answers that looked identical;
the cause was `git archive` with `core.autocrlf=true` writing CRLF into quoted multi-line
fields, which the workbook holds as LF. That is layout, not content, so the gate now
compares whitespace-normalised cells and a test pins it (142nd test). A real content change
still fails, which the edited-answer test asserts.

Not verified: the workflow itself has never run on GitHub, and a clean clone
(`embeddings/` absent) skips the two end-to-end CLI query tests through a new
`requires_index` marker instead of exercising them, so CI does not cover the exact-subject
filter end to end. First push is the first evidence the workflow is green.

### 1 Dec 2026 — queue created; item 1 started

Ranked the list above from the conversation history plus three read-only counts
(subject-label keyword hits, personal-data questions, answer-length
distribution). Nothing was changed in the dataset to produce it.

Item 1 in progress: built `audit_subject_labels.py`, a nearest-centroid check
over the existing question embeddings, to produce a reviewable mislabel list
without spending tokens.

### 1 Dec 2026 — item 1 done: subject-label audit + 38 relabels

At margin 0 the centroid check proposes 611 candidates (2.6%), but most are
defensible either way (a Java question that mentions BFS belongs to Java as much
as to Data Structures). The actionable subset is rows whose *soft* subject holds
plainly technical content: 39 rows, 37 of them in **Behavioral & Career**. All 39
were reviewed by hand and 38 relabelled through `subject_relabels.csv` and
`relabel_subjects.py`: Redux/RxJS/jQuery/babel/ES6 rows to JavaScript or React,
stack-heap and language-design rows to General Computer Science, queue and array
rows to Data Structures & Algorithms, the two Vue directive rows to Vue.js, plus
ArrayList, immutability, session-hijacking and board-game-AI cases. Three rows
were deliberately kept: two Education questions about data analytics in
teaching, and one behavioural question about explaining legacy code to a
non-technical manager.

Effect: soft-subject rows closer to a technical subject fell **39 → 3**, and the
three left are exactly the keeps. Behavioral & Career 599 → 562, JavaScript
332 → 340, React 246 → 252, General Computer Science 12 → 17 (still flagged).
Coverage held at 138/138, flagged rows 82 → 87, still six thin subjects. The
relabel changes the index fingerprint, so the index was rebuilt (23,513 x 384),
the workbook regenerated, the audit passed and 133 tests passed.

Known scope limit: this audit measures soft-vs-technical confusion only. Java vs
JavaScript vs C++ mix-ups are not measured and would need a second pass.

Next: item 13 (the generic-prose family behind the opening-template
concentration and most of the 91 wrong answers), which is now the largest open
defect.

### 1 Dec 2026 — item 3 started: alignment scan, findings only (no dataset change)

`audit_alignment.py`: TF-IDF lexical screen over all 23,513 rows, then semantic
confirmation of the worst 400 with the shipped embedder.

- Lexical screen: median question↔answer cosine 0.031; **920 rows** whose answer
  reuses no question term at all. That number is mostly template usage, not
  misalignment: dropping the 789 boilerplate rows and every opening-template
  family leaves 2,317 rows whose median rises to 0.167.
- Worst semantic matches after those exclusions fall into three classes:
  (a) **4 rows** answer as the source chatbot — "I am an AI assistant chatbot
  developed by Dinh Xuan Huy, fine-tuned on his resume…" for "Who are you?",
  "What is your full name?", "What name is on your CV?";
  (b) **16 rows** contain a literal placeholder `n` from a broken template
  ("If I owned n event-driven architecture…", "For n efficient system…");
  (c) **65 rows** come from an unmeasured generic family ("It is important
  because it helps address common challenges in X"), several under a subject
  that does not fit — an MVC question labelled Machine Learning.
- **2 rows** invent a full name (Alex Martinez, Alexei Mikhailovich), so the
  persona differs between rows.
- Separately measured: **16 opening templates cover ~20,700 rows (88%)** — the
  template concentration is far larger than the 789-row "boilerplate" figure
  `DATA_LIMITATIONS.md` quotes, and that figure measures only whole-answer
  boilerplate.

Caveat recorded here so it is not lost: semantic cosine ranks, it does not
judge. Several low-scoring pairs are correct answers to short questions (the 3D
Gaussian Splatting answer is on topic); the defects above were identified by
reading the text, not by the score alone.

Next: the owner reviews this list. (a)+(b)+names are queued as item 12, the
template policy as item 13, both after the decision on item 2's rubric.

### 1 Dec 2026 — item 12 done: 50 defective answers rewritten

**The first count was wrong.** The 22 rows reported from the alignment scan came
from a pattern that only matched `owned n` and `n efficient`; widening it to
`For n <word>` and the other observed forms found **50** rows: 4 chatbot leaks,
44 placeholder `n`, 2 invented names. All 50 were rewritten rather than the 22,
since they are the same defect.

Four passes against a 60-request cap: 60 requests (35 accepted) → 26 (14) → 5
(2) → 1 (1). **92 requests, 52 answers accepted, no daily-quota stop.** The
rejections were the guard catching invented metrics in the replacements, so the
last passes carried an explicit "no digits" instruction.

Persona decision recorded: the six identity rows now all use one name, **Alex
Petrov**, and no other persona name appears. That name is fictional, which is
consistent with the corpus convention (the email and phone answers also invent
plausible details), but the inconsistency and the chatbot leak were defects.

Result: 0 leaked personas, 0 placeholders, 0 non-canonical names; 50 rows
changed; typography cleaned (49 characters, 16 rows). The index was **not**
rebuilt - answer-only edits leave the fingerprint valid, confirmed by a query
answering without a rebuild. Workbook regenerated, audit PASS, 133 tests pass.

Remaining: item 13 (opening-template policy) is still open, and item 2 needs
the rubric decision.

### 1 Dec 2026 — item 2 started: rubric + 40-row pilot

`CORRECTNESS_RUBRIC.md` defines five verdicts (`C` correct and specific, `S`
correct but generic, `P` partly correct, `W` wrong, `U` unjudgeable), eight
decision rules, seven error tags, the sampling frame and the reporting format.
`sample_correctness.py` draws the sample reproducibly: strata are
`subject x difficulty`, visited in a seeded order (seed 20261201), one row each.

Pilot: 40 rows, 30 subjects, 13 Easy / 14 Medium / 13 Hard.
**`C` 8 (20%), `S` 6 (15%), `P` 10 (25%), `W` 16 (40%)** — correct-or-generic
14/40 = **35%**. By difficulty: Easy 46%, Medium 21%, Hard 38%. Tags: off-topic
9, boilerplate 6, factual 5, incomplete 5, fabricated 1. Grades and reasons are
in `correctness_pilot_grades.csv`.

The pilot's main finding is structural: **15 of the 16 `W` rows are the same
generic delivery-process prose** (the family behind the 88% opening-template
concentration in item 13). They are not wrong claims, they are no claims — a
question about Kafka partitioning gets "clarify the outcome the business needs".
Only one `W` is a fabricated figure in the ordinary sense. The genuinely wrong
technical statements are a smaller group inside `P`: React Router v4 has no
`useLocation`, React does not diff children with a two-pointer walk, and the
TameMini-GS "O(N) to O(1)" claim cannot hold.

Two rubric rules were added because the sample forced them: unverifiable project
narratives cap at `S` (rule 9), and questions that cannot be answered in the
requested medium are graded on what prose can supply (rule 10).

Open before the 200: owner sign-off on the standard, and a human spot-check of
≥10 pilot rows, since the grades come from the same model family that wrote the
answers.
