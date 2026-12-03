# Answer-correctness rubric

Purpose: measure how often the reference answers are *substantively correct*.
`audit_dataset.py` proves the file is well-formed, clean and free of invented
figures. None of that says an answer is right, and this rubric is the separate,
slower judgement that does.

The unit of judgement is **one row: the question and its answer**. Style is out
of scope — chatter, length, formality and markdown are measured elsewhere
(`audit_dataset.py`). A beautifully written wrong answer is wrong here.

## Verdicts

| Code | Name | Test |
|---|---|---|
| **C** | Correct and specific | Every substantive claim is true; the answer names the mechanism, option or trade-off the question asks about. A senior engineer would accept it in an interview. |
| **S** | Correct but generic | The claims are true and nothing is misleading, but the answer would pass for almost any question in its subject: no mechanism, no named technique, no decision. Usable as a hint, not as a reference. |
| **P** | Partly correct | Right idea, at least one real defect: a key step missing, a wrong detail inside an otherwise sound answer, a wrong term, or an answer that is right for a different reading of the question. Would need correcting before use. |
| **W** | Wrong or misleading | The central claim is false, the answer is off-topic, or it is boilerplate with no content. Using it would teach an error. |
| **U** | Unjudgeable | The question asks for a private fact the corpus cannot know (a person's name, phone number, employer), so no answer can be checked against reality. Excluded from the rate, reported separately. |

### Decision rules

1. **Judge the claims, not the tone.** Confidence, first person and invented
   project history are not evidence of correctness in either direction.
2. **A vague true statement is `S`, not `P`.** "Caching improves performance"
   is true and useless; it earns `S`. `P` requires an actual defect.
3. **One wrong claim that matters makes it `P` at best, `W` if it is the
   answer's core.** A definition that drifts into a false mechanism is `W`.
4. **Completeness is judged at the question's stated difficulty.** Easy: the
   core idea is enough for `C`. Hard: `C` also needs the trade-off or failure
   mode a hard question is really probing.
5. **Fabricated metrics or company names are a blocker, not a grade.** The
   audit already rejects them; if one survives, record `W` and the tag
   `fabricated`.
6. **Answering the question is `S` at best if the question is unanswerable.**
   Personal-fact questions get `U`; a generic self-description is not graded
   `W` for dodging, because the corpus convention is to invent a persona.
7. **Ambiguity is resolved against the most reasonable reading.** If the row is
   right for reading A and wrong for reading B, grade the reading the question
   most likely means and note the ambiguity.
8. **Do not reward length.** A long answer with one error is worse than a short
   correct one.
9. **An unverifiable project narrative caps at `S`.** Answers to named internal
   projects ("in Gwen I built…", "in TameMini-GS the culling…") describe work
   the corpus cannot check. Grade the technique described: plausible and
   correct earns `S`, never `C`. If it states a figure, grade `W` + `fabricated`.
10. **A question that cannot be answered in the requested medium** ("write a
    pictorial diagram") is graded on what prose can supply: naming the
    components and their relationships can be `C`; delivery-process prose with
    no architecture is `W`.
11. **Precedence when rules collide:** a demonstrably false technical claim
    (rules 3, 13) and a fabricated figure or company (rule 5) both beat the
    unverifiable-narrative cap in rule 9. The cap applies only when nothing in
    the answer can be shown false; "10-percent" written in words is still a
    fabricated figure.
12. **`P` needs a correct domain claim; `W` is the verdict for pure process.**
    To earn `P` the answer must contain at least one substantive, subject-
    specific claim that is right. A narrative that could be pasted under any
    question in the subject is `W`, however many priorities, stakeholders or
    rollback plans it mentions. This was the one place the 40-row pilot was
    inconsistent: the same delivery-process prose was graded `P` twice and `W`
    seven times.
13. **Any false technical claim is `P` at minimum, even if peripheral.**
    Being a side remark does not earn `C`; uniformity here matters more than
    severity, because a peripheral error still teaches the reader something
    false.

14. **A personal-fact question stays `U` even when the answer invents the fact.**
    Rule 5 (fabricated figures) and rule 11 (precedence) are about claims the
    corpus makes about the world; under rule 6 the persona's phone number,
    certifications, degree and major are props, and there is no true value to
    check them against. Grade `U`, and report the invented specifics separately
    as a data-quality note rather than as a correctness failure.

### Error tags (record with `P` and `W`)

`factual` — a claim is false · `incomplete` — missing the step that matters ·
`off-topic` — answers a different question · `boilerplate` — no content ·
`fabricated` — invented metric/company · `wrong-level` — true but answers an
easier or harder question than asked · `ambiguous` — the question itself is
unclear.

## Sampling

- Population: all rows in `combined_dataset.csv`.
- Frame: stratified by `subject × difficulty` (138 strata). Rows are shuffled
  inside each stratum and taken one per stratum per round, strata in a seeded
  random order, so N = 200 is filled by two rounds. A row appears at most once.
  The draw is reproducible from the CSV, the seed and N alone.
- Pilot: **40 rows** (`sample_correctness.py --n 40`) to agree the standard.
- Full run: **200 rows**, same procedure, different seed, disjoint from the
  pilot so the standard is not tuned on the rows it is measured on.
- Verdicts are recorded in a CSV (`row, question, subject, difficulty, verdict,
  tag, reason`) so the rate is recomputable and every grade is auditable.

## Self-review of the pilot (before the 200-row run)

Re-reading the 40 grades against these rules found:

- **One wrong verdict.** Row 36 (DefenseTech, data imbalance) was graded `P` for
  "handles the priority conflict"; its text is the generic delivery-process
  family with no claim about imbalance, so under rule 12 it is `W`. Amended, and
  the pilot now reads `C` 8, `S` 6, `P` 9, `W` 17 — correct-or-generic unchanged
  at 35%.
- **Rules 11–13 added.** Precedence between the false-claim rules, the fabricated
  figure (row 22, kept `W`) and the unverifiable-narrative cap (rows 31, 38, kept
  `S`) was unstated; so was the `P`/`W` boundary above.
- **Kept deliberately, with the tension noted.** Row 6 stays `P`: "why are you
  interested" answered with a list of liked activities misses the reason, which
  is the question, so it is incomplete rather than merely vague (rule 2). Row 5
  stays `P` on a peripheral false detail because rule 13 makes strictness
  uniform; row 32's error is central, row 5's is not, and both are `P`.
- **Row 25's tag** is `incomplete`, though its answer also contradicts itself
  (runtime "unchanged" while pruning); the verdict is the same either way, so
  the tag stays on the dominant defect.

## Pilot (1 December 2026, seed 20261201, 40 rows)

Result: `C` 8 (20%), `S` 6 (15%), `P` 10 (25%), `W` 16 (40%). Correct-or-generic
14/40 = **35%**; strictly correct 8/40 = **20%**. By difficulty: Easy 46%,
Medium 21%, Hard 38% correct-or-generic. Tags: off-topic 9, boilerplate 6,
factual 5, incomplete 5, fabricated 1.

What the pilot changed in the rubric: rules 9 and 10 above, both added because
the sample forced the question. It also showed that the failures are dominated
by one family — 15 of the 16 `W` rows are the same generic delivery-process
prose, which contains no wrong claim because it contains no claim; only one is
factually wrong in the ordinary sense. That distinction is the reason `S` and
`W` have to be separate: without it, the rate would conflate "empty" with
"false".

Caveat: the pilot was graded by the same model family that generated the
answers, so the rate needs a human spot-check of at least 10 rows before it is
quoted as a result.

## 200-row run (3 December 2026, seed 7)

Sample: 200 rows, disjoint from the pilot (`sample_correctness.py --n 200
--seed 7 --exclude .qkeep/correctness_pilot.csv`), Easy 70, Medium 63, Hard 67,
46 subjects. Grades: `correctness_grades_200.csv`.

Result: `C` 65 (32.5%), `S` 21 (10.5%), `P` 18 (9.0%), `W` 91 (45.5%), `U` 5
(2.5%). Correct-or-generic 86/200 = **43.0%**; strictly correct 65/200 =
**32.5%**.

| Difficulty | n | C | S | P | W | U | C+S | W |
|---|---|---|---|---|---|---|---|---|
| Easy | 70 | 24 | 7 | 5 | 29 | 5 | 44% | 41% |
| Medium | 63 | 20 | 10 | 7 | 26 | 0 | 48% | 41% |
| Hard | 67 | 21 | 4 | 6 | 36 | 0 | 37% | 54% |

Tags on `P`/`W` rows: off-topic 50, boilerplate 40, incomplete 13, factual 5,
fabricated 1.

Examples, one per verdict:

- `C` — *C++ (Hard), memory corruption under load*: "I capture core dumps and
  run the service under AddressSanitizer and UndefinedBehaviorSanitizer in a
  load-test environment… I fix it and prove it with the sanitizer build in CI."
  Also `C`: the thread-safe queue (lock plus condition), the die-game and coin
  probability rows (the pairing argument for the exact 1/2), and the legacy
  test strategy (bug-tracker hotspots, characterisation tests, changed-line
  coverage, flaky quarantine).
- `S` — *Machine Translation (Gwen), evaluation*: reference set of news, legal
  and conversational text, BLEU/METEOR/chrF, precision/recall, human review of
  low-confidence samples. Correct technique, unverifiable project, so the
  rule-9 cap applies.
- `P` — *Angular, importing the same module twice*: "declarations are compiled
  once" is right, but NgModule instances are per import and services are
  singletons only when provided at root. Also `P`: the RMSE answer writes
  `sqrt(mean(error)^2)` instead of `sqrt(mean(error^2))`, and the PHP answer
  calls `$$message` a "reference variable" when it is a variable variable.
- `W` — *Version Control (Medium), "what is a merge conflict, and how do you
  resolve it in Git"*: "I would first understand the situation and the people
  involved, then communicate openly and agree on a clear plan." No Git, no
  conflict, no resolution; the same paragraph would fit a question about a
  disagreeing colleague. 50 of the 91 `W` rows are this shape.

What the run adds to the pilot:

- **The family is confirmed, not the rate.** 90 of 91 `W` rows carry no false
  claim — 50 answer a different question and 40 say nothing — so the dominant
  defect is absence, not error. Only 5 rows in 200 make a false technical claim
  and 1 states a fabricated figure.
- **Difficulty is the pattern.** Hard rows are the worst (54% `W`), while Medium
  (48%) is marginally better than Easy (44%): the scenario-style questions
  ("given our HIPAA system and a latency spike…") are the ones the process prose
  cannot answer, and those cluster in Hard.
- **Rule application held up.** Grading the 200 rows used rules 11–13 without a
  new inconsistency: all 18 `P` rows split cleanly into 13 `incomplete` (right
  domain, missing the step the question asks for) and 5 `factual` (rule 13,
  peripheral or central alike), and the one fabricated figure (row 134,
  "training under an hour on a single node") was graded `W` by rule 5 exactly as
  the pilot's row 22 was.
- **One precedence question was still open** and is now rule 14: rows 46, 116,
  138 and 177 are personal-fact questions whose answers invent a score, a phone
  number and a major. They are `U`, with the invented specifics listed under
  data-quality notes, because there is no ground truth for rule 5 to test.
- **Three subject labels were wrong in context** (row 99, Click mixins, and row
  112, array methods, under Behavioral & Career; row 163, class vs function
  components, under Object-Oriented Programming). Fixed on 3 December
  (`subject_relabels_correctness.csv`, four rows including row 112's mutation
  twin). None of them was in the 38-row pass, and the defect is not scattered: a
  lexical screen (`audit_soft_labels.py`) finds 126 of the 559 remaining
  Behavioral & Career rows are technical questions, while the other five soft
  subjects are clean. That is item 14 in `FOLLOW_UPS.md`, not a one-off.

Caveat, unchanged and now twice as large: both runs were graded by the same
model family that generated the answers. The 43% figure needs a human spot-check
of at least 10 rows before it is quoted.

## Reporting

State the rate as `(C + S) / judged` and `C / judged`, with `U` excluded and
counted separately; give the per-difficulty breakdown, the per-tag counts, and
at least five quoted examples spanning `C`, `S`, `P` and `W`. A single overall
percentage without the breakdown is not a result.
