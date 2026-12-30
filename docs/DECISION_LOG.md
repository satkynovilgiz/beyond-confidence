# Decision log

| Date | Decision | By |
| --- | --- | --- |
| 27 Dec 2026 | Focus on verification and recovery in agents; multilingual work is at most one extra experiment | Ilgiz Satkynov |
| 27 Dec 2026 | Study recovery across multi-step workflows under a limited budget | Ilgiz Satkynov |
| 27 Dec 2026 | Start with an affordable pilot; no paid compute without approval | Ilgiz Satkynov |
| 27 Dec 2026 | Drop "learned recovery policy" as the contribution, because of EDGAR and Trace Triage | Proposed by Claude |
| 27 Dec 2026 | Study when finding the faulty step is worth its cost | Proposed by Claude, open to change |
| 27 Dec 2026 | Proceed with the research question; changes are committed by the author, not pushed automatically | Ilgiz Satkynov |
| 27 Dec 2026 | No Cohere Labs Community logo until permission and an official file are supplied | Ilgiz Satkynov |

## Defaults open to change

| Choice | Default | Reason |
| --- | --- | --- |
| Model | Qwen3-4B, thinking off | Open and small |
| Token value | 0.02 per 1,000 tokens, fixed before the run | A practical middle; the full range is reported |
| Pilot domains | Maths, science lookup, planning | Exact checks without running generated code; coding needs a sandbox |

## Contributions

- **Ilgiz Satkynov:** research theme, scope, target domains, integrity rules and approval of spending.
- **AI-assisted (Claude):** literature search, gap analysis, protocol draft, break-even model, code, tests, tasks, figures, posters and manuscript drafts.

## Audit before the first real run, 27 December 2026

| Problem in version 0.1 | Consequence | Change in version 0.3 |
| --- | --- | --- |
| Faults hit only the first call or the call before last | A locator that always guesses "step 1" would look skilled | Position drawn at random within each half; the best fixed guess is reported next to accuracy |
| The pointer was compared with no note at all | "Where it failed" was mixed up with "it failed, try route B" | A general warning at every resume point, as a control |
| The comparisons behind H2 and H4 were not computed | The hypotheses could not be tested | A block of planned comparisons with one primary comparison |
| Equal-cost restarts were unwarned | The strongest simple baseline was missing | Warned restarts of equal cost added, and made primary |
| The gate was trained on its own models' fitted outcomes | A diagnosis would look better than it is | Gains are measured on tasks the outcome models have not seen |
| The calculator accepted long expressions | Tasks could collapse into one step | One operation per call |
| 45 failures | Interval about 12 points either way, with 89% coverage | Up to 90 failures from 72 tasks: about 8 points, with 92% coverage |
| Recovery attempts were stored as counts | No failure analysis or examples | Full trajectories and a reason for each failure |
| A model that ignores the format would use the whole call limit | Wasted computing time | Early stop after the first attempts |

## Setup test with the real model, 27 December 2026

Qwen3-4B was run on a T4 GPU with version 0.2 (30 first attempts, 28 failed), then on 48 fault-free practice tasks. These runs checked the setup. They are not results, and their tasks are not used in the study.

| Seen in the transcripts | Change in version 0.4 |
| --- | --- |
| Valid actions wrapped as `{"tool_call": {...}}` were rejected | Common wrappers are accepted |
| Long formulas were sent again and again after an error | The calculator takes two numbers and one operator |
| Steps were skipped, such as multiplying by the number of days | Each action starts with a short thought, as in ReAct |
| Fault-free practice tasks solved: maths 8 of 16, science 3 of 16, planning 0 of 16 (before the last two changes) | A smoke test must pass before the full run; planning tasks are now chains with a named empty room |
| 7,337 silent calls looked like a frozen program | Progress is printed, and the smoke test is smaller |

With both changes in place, on 48 fault-free development tasks (not used in the study):

| Model | Solved | Maths | Science | Planning |
| --- | --- | --- | --- | --- |
| Qwen3-4B, no reasoning mode | 18 of 48 | 6 of 16 | 2 of 16 | 10 of 16 |
| Qwen3-8B, 4-bit, no reasoning mode | 17 of 48 | 10 of 16 | 2 of 16 | 5 of 16 |

Neither meets the rule of 80%. On 28 December, Qwen3-4B with a written plan solved 31 of 48 on the same development tasks (maths 15, science 8, planning 8). Its reasoning mode was too slow on a T4 for the full study. Version 0.4.1 therefore adds an optional plan step and a hosted open-weight model, which must pass the same rule.

A model must solve at least 80% of fault-free tasks before the study (set by Ilgiz Satkynov), and at least 60% in each domain (added by Claude, open to change). The full run uses a new seed. The final practice test, the smoke test and the full run all use different tasks.

## Task wording and choice of model, 28 December 2026

Qwen3-14B (4-bit) solved 26 of 48 development tasks acting directly and 23 of 48 with a plan. Its transcripts showed skipped operations, such as the last multiplication in a heating problem. Claude changed the wording so that every task states its procedure in words (version 0.5.0). Numbers, tools, faults and checks did not change.

| Qwen3-14B, 4-bit, new wording | Solved | Maths | Science | Planning |
| --- | --- | --- | --- | --- |
| Development tasks (seed 999) | 46 of 48 | 16 of 16 | 15 of 16 | 15 of 16 |
| Held-out practice tasks (seed 20261230), run once | 45 of 48 | 15 of 16 | 15 of 16 | 15 of 16 |

The held-out test is the official gate, and it passed. The cost of the change: the tasks are easier than ordinary ones, so the study says less about agents that must work out the procedure themselves. The change was made before any recovery data were collected with this model.

Before the full run started, Claude changed the order of the recovery work: failures are processed in the seeded random order, one per domain at a time, not task by task. Each recovery attempt is also a separate job, which keeps the GPU busy. In a test with the stand-in model, the calls and records were identical to those of the earlier code. If the free GPU session ends early, or a deadline comes first, the finished part is still a random sample. Any report on part of the failures must be called interim, state its size and say that the clock, not the results, set it.

## Lost session, 28 December 2026

The smoke test passed all checks (6.4 million tokens, 12 failures studied). The full run started at 15:26 and Google ended the free session about 12 minutes later, at 216 of 360 first attempts, because of its usage limits. No backup had been made, so the raw files of the 28 December validation, the smoke test and the partial run are lost. Only the scores noted at the time remain. No recovery result was seen. The validation will be repeated and its files kept.

Changes: the program can use one model server per GPU, saves a halfway result on the first 15 failures per domain of the random draw, and runs in the background on Kaggle. The halfway point was fixed before any result was seen. Any report of it must be called interim.

## Halfway result and a fault in the notes, 28 December 2026

The halfway report (45 failures) printed at about 19:15. The primary comparison was -27.2 points [-42.3, -13.0] against trusting the diagnosis. Claude judged one figure implausible: resuming just before a transient fault succeeded in 99% of attempts without a note and 4.5% with a correct pointer. The cause was found in the code. Notes were placed at the end of every later prompt, so the pointer kept saying that "the step taken at this point" was the cause after the step had been redone. 194 of 642 pointed attempts ran out of steps.

The interim paper reports the number and does not interpret it. The fix places each note once, at the resume point. **This change was made after seeing the halfway results.** Any paper that uses the corrected run must say so and also report the first run. The general warning had the same placement and changes too. Attempts without a note are not affected.

## First full run finished, 28 December 2026

90 failures, 46,238 calls, 45.6 million tokens on Kaggle (2 x T4). Primary comparison: -26.2 points [-35.4, -17.0], not interpreted because of the repeated notes. The paper reports first attempts, attempts without a pointer, simple policies and diagnosis accuracy. Still open: the hand check of 20 failed runs, reading the diagnoses, and the run with corrected notes.

## Corrected run approved, 28 December 2026

At 21:58 Ilgiz Satkynov approved a second full run with the corrected notes (version 0.6.0). Tasks, faults, model, seeds, hypotheses, primary comparison and analysis are unchanged. Only the placement of the notes differs. Both runs will be reported.

## Checks of the first full run, 28 December 2026

Claude read 20 failed runs (7 arithmetic, 7 science, 6 planning, drawn at random) and found no scoring error. A separate rescoring agreed with all 360 first attempts and 2,724 recovery attempts with numeric answers. The low diagnosis accuracy is explained: in 61 of 86 cases the model said that only the final answer was wrong.

## Corrected run finished, 29 December 2026

90 failures, 36,799 calls, 34.2 million tokens, version 0.6.0. Primary comparison: -10.4 points [-18.5, -2.3] for trusting the model's own diagnosis. Diagnosis accuracy 3.6%. Break-even accuracy 57% [33, 89]. A perfect locator gains 17.4 points [3.7, 31.6]. Attempts without a note agree with the first run. Scoring check: 20 failed runs read by Claude and a separate rescoring of 360 first attempts and 2,682 recovery attempts, with no disagreement. Of 45 failed attempts with a correct pointer (arithmetic and science), 30 reused the wrong result quoted in the note.

## Repository redesign, 29 December 2026

The author asked for a visual README with diagrams, measured charts, final PDFs and reproducible experiments. Claude wrote it, drew the banner and diagrams, and added `scripts/reproduce.py`, which recomputed every published number without a difference. No logo is used, because permission has not been confirmed.

## Posters, 29 December 2026

The author set the content and structure of the final posters, rejected a first colourful version, and chose a minimalist direction. Claude designed and built both versions. Every measured number is read from the second run. The author reports permission to use the Cohere Labs logo; it is not shown yet, because the file at hand is the Cohere company logo.

## Problems found and fixed

- A transient fault could fire again after a rollback to the step before it. A test caught this before any real run.
- Replay could apply a persistent fault to an identical request made before the fault first fired, so a recovery could start from a wrong state. Fixed in version 0.3.1, with a test, before any real run.
- The Ollama tag `qwen3:4b` points to the separate thinking-only model, not Qwen3-4B. The fallback now names `qwen3:4b-q4_K_M`. It is a 4-bit version, so a fallback run must be reported as such.
- Git on Windows could change line endings in the recorded runs and break their checksums. `.gitattributes` now prevents this.
- The first draft linked CAVEAT to the wrong record. Every link in NOVELTY.md was then checked against an index.
- The first break-even formula let a wrong diagnosis still give useful guidance. It was corrected: the accuracy needed in the example with a 20-point gain rose from 44% to 56%.
- `paper/make_results.py` crashed on a run already in `results/`, and its output would have replaced the final results section. It now writes a draft that the paper does not load.
- The poster looked for the logo in a different folder from the paper. Both now use `assets/brand/`.
