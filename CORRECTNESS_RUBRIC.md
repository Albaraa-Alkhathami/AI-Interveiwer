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

### Error tags (record with `P` and `W`)

`factual` — a claim is false · `incomplete` — missing the step that matters ·
`off-topic` — answers a different question · `boilerplate` — no content ·
`fabricated` — invented metric/company · `wrong-level` — true but answers an
easier or harder question than asked · `ambiguous` — the question itself is
unclear.

## Sampling

- Population: all rows in `combined_dataset.csv`.
- Frame: stratified by `subject × difficulty`, one row per stratum, strata
  visited in a seeded random order (`seed 20261201`) so the draw is
  reproducible from the CSV alone. A row appears at most once.
- Pilot: **40 rows** (`sample_correctness.py --n 40`) to agree the standard.
- Full run: **200 rows**, same procedure, different seed, disjoint from the
  pilot so the standard is not tuned on the rows it is measured on.
- Verdicts are recorded in a CSV (`row, question, subject, difficulty, verdict,
  tag, reason`) so the rate is recomputable and every grade is auditable.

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

## Reporting

State the rate as `(C + S) / judged` and `C / judged`, with `U` excluded and
counted separately; give the per-difficulty breakdown, the per-tag counts, and
at least five quoted examples spanning `C`, `S`, `P` and `W`. A single overall
percentage without the breakdown is not a result.
