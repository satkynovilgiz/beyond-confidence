# Novelty analysis, 27 December 2026

## What already exists

| Study | Already does | Leaves open |
| --- | --- | --- |
| [EDGAR](https://arxiv.org/abs/2612.05065), closest | Learns whether to continue, roll back or restart from outcomes of branches run from one state, under matched budgets | Its controller does not choose whether to buy a diagnosis; no true-location or accuracy test; no blind restart at equal cost |
| [FIX](https://arxiv.org/abs/2610.25776) | Plans checks and repairs under a budget by look-ahead | Starts from a verified fault; wrong locations not studied; no blind restart |
| [Trace Triage](https://arxiv.org/abs/2612.09291) | Learns which of six recovery actions to use | No location output; labelling and diagnosis cost not charged; cost-aware routing left as future work |
| [Rollback-Induced Reflection](https://arxiv.org/abs/2609.18304) | Chooses when and where to roll back; beats restart | No true-location test |
| [CUADebug](https://arxiv.org/abs/2608.02643) | Compares human and machine root causes for repair | No blind retry; debugger cost not reported separately |
| [Conformal attribution](https://arxiv.org/abs/2605.06788) | Rolls back to a step set with fixed coverage | Coverage not tied to cost; no true-location or restart comparison |
| [DARC](https://arxiv.org/abs/2608.11772) | Tests right against wrong failure *types* | One diagnosis per task family, no step location |
| [AgentTether](https://arxiv.org/abs/2607.06273) | Beats blind retry with 13% fewer tokens | Does not vary diagnosis accuracy |
| [Decision value of monitors](https://arxiv.org/abs/2610.36544) | Shows accuracy is a poor guide to *when* to restart | Does not study *where* a failure happened |
| [Verifier placement theory](https://doi.org/10.5281/zenodo.25156708) (abstract read) | Models chains with imperfect localization | No measurements on real agents |
| [CAVEAT](https://doi.org/10.21203/rs.3.rs-11035327/v1) and [SeVRA](https://arxiv.org/abs/2606.19808) | Choose whether to verify an answer, and how | One answer at a time, no step to go back to |

A [2026 survey](https://doi.org/10.1109/tse.2026.3717765) reports that fault locations are rarely used by repair methods and asks for metrics based on repair.

## The gap

We found no study that does all of the following:

1. measures recovery as a function of how accurately the faulty step is found
2. charges the diagnosis to the same budget
3. compares it with restarts that spend the same amount
4. lets the agent decide whether a diagnosis is worth buying

## Claims to avoid

- First learned recovery policy, rollback method or budgeted repair. EDGAR, FIX, ARCHER and others precede us.
- First use of value of information. The idea dates to Howard (1966), and CAVEAT applies it to verification.
- First evidence that accuracy is a poor proxy for usefulness. The monitor paper shows this for timing.
- General results for coding or real-world agents from the simulated pilot.

## Risk

This area moves quickly: EDGAR and Trace Triage appeared this month. If the main experiment is delayed, someone may close the gap. Search again before the main run and before submission.

Papers were read through an automatic reader, or as excerpts and summaries from a paper index. Check exact numbers before citing them.
