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
| Token value | 0.02 per 1,000 tokens | A practical middle; the full range is reported |
| Pilot domains | Maths, science lookup, planning | Exact checks without running generated code; coding needs a sandbox |

## Contributions

- **Ilgiz Satkynov:** research theme, scope, target domains, integrity rules and approval of spending.
- **AI-assisted (Claude):** literature search, gap analysis, protocol draft, break-even model, code, tests, tasks, figures, posters and manuscript drafts.

## Problems found and fixed

- A transient fault could fire again after a rollback to the step before it. A test caught this before any real run.
- The first draft linked CAVEAT to the wrong record. Every link in NOVELTY.md was then checked against an index.
- The first break-even formula let a wrong diagnosis still give useful guidance. It was corrected: the accuracy needed in the example with a 20-point gain rose from 44% to 56%.
