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

## Problems found and fixed

- A transient fault could fire again after a rollback to the step before it. A test caught this before any real run.
- Replay could apply a persistent fault to an identical request made before the fault first fired, so a recovery could start from a wrong state. Fixed in version 0.3.1, with a test, before any real run.
- The Ollama tag `qwen3:4b` points to the separate thinking-only model, not Qwen3-4B. The fallback now names `qwen3:4b-q4_K_M`. It is a 4-bit version, so a fallback run must be reported as such.
- Git on Windows could change line endings in the recorded runs and break their checksums. `.gitattributes` now prevents this.
- The first draft linked CAVEAT to the wrong record. Every link in NOVELTY.md was then checked against an index.
- The first break-even formula let a wrong diagnosis still give useful guidance. It was corrected: the accuracy needed in the example with a 20-point gain rose from 44% to 56%.
