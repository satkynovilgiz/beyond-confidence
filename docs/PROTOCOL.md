# Pilot protocol, version 0.4

Written before the full run. A setup test with the real model led to version 0.4; its tasks are not part of the study. The protocol is fixed from the first full run on. The reported run used software version 0.6.0, which follows this protocol; one software fault in the notes was corrected after a first full run. The [decision log](DECISION_LOG.md) lists what changed from version 0.1 and why.

## Question

After an agent fails, when is it worth paying to find the faulty step before recovering?

## Idea

A diagnosis can help in two ways: it saves redoing good steps, and it tells the agent what to avoid. It can also hurt, by costing tokens or pointing at the wrong step. With T steps of cost c, diagnosis price d and token value lambda, trusting a named step equals restarting when accuracy is

    a* = [(s_restart - s_kept)/2 - lambda (c (T-1)/2 - d)] / [s_guided - (s_restart + s_kept)/2]

- `s_restart`: success when the fault was removed without correct guidance
- `s_guided`: success when the fault was removed and the right step was pointed out
- `s_kept`: success when the faulty step was kept

This assumes that the fault is equally likely at any step and that wrong guesses are spread evenly. Proofs are in the supplement, and the tests check the formula.

If the pointer adds nothing, short tasks need a near-perfect diagnosis. If the pointer raises success, a mediocre one can be enough. The pilot measures which case holds.

## Design

- 24 tasks in each of three domains: maths, science lookup and planning.
- Five runs per task: clean, and one silent fault placed at a random call in the first or second half of the task, transient or persistent. A persistent fault returns if the agent repeats the same request on route A.
- Each action starts with a short thought. The calculator takes two numbers and one operator, so a task cannot be collapsed into one step.
- Up to 30 failed runs per domain, picked by a seeded random order.
- One diagnosis per failure.
- Branches: resume after every step with no note, with a general warning, or with a pointer to the suspected step (2 repeats each; 6 for a full restart); keep everything and reconsider (2 repeats).
- Temperature 0.7 for actions and 0 for diagnosis.

The failure signal comes from an exact checker. Detecting failure without one belongs to the main study.

## Policies

| Policy | Diagnosis |
| --- | --- |
| Stop; restart; restart with a general warning; reconsider; redo last step | No |
| Diagnose and trust the most likely step | Yes |
| Diagnose and go back to 80% coverage | Yes |
| Learned value, never or always diagnosing | No or yes |
| **Candidate: learned value, diagnosis bought only when worth it** | Decided per failure |
| True fault step; best action per failure | Reference only |

The candidate learns from recovery outcomes, not fault labels. Learned policies are scored on tasks they were not trained on. A second analysis holds out a whole domain.

## Hypotheses

| | Prediction | What would count against it |
| --- | --- | --- |
| H1 | Recovery rises with diagnosis accuracy, but the accuracy needed depends on task length and price | Same break-even everywhere |
| H2 | Most of the benefit comes from telling the agent where it went wrong, not from saved work | Pointer and general warning do equally well at the true fault |
| H3 | A restart with a general warning matches diagnosis at equal cost on short tasks | Diagnosis wins at equal cost |
| H4 | Buying a diagnosis selectively beats always and never buying one | No gain over the better of the two |

H3 predicts that a simple baseline is hard to beat. If it holds everywhere, the finding is negative and still useful.

## Primary comparison

Fixed in advance: **success of "diagnose and trust the most likely step" minus success of repeated warned restarts that cost the same**, paired within failures, with a 95% interval over tasks. Everything else is exploratory and is not adjusted for multiple comparisons.

Simulated data with assumed success rates suggest that 90 failures from 72 tasks give an interval of about 8 points either way, which covers the true value 92% of the time. The first design, 45 failures from 36 tasks, gave about 12 points and 89%. Both fall short of the nominal 95%, so borderline intervals must be read with care. Run `python scripts/design_precision.py` to repeat this.

## Measures

Success, tokens, utility (success minus 0.02 per 1,000 tokens, with the full range from 0 to 0.1 reported), success against repeated restarts at the same cost, diagnosis accuracy and break-even accuracy. Intervals are 95% bootstrap intervals over tasks. They leave out variation from refitting the policies.

## Limits

- One small model, simulated tools and short tasks.
- Injected faults are cleaner than natural ones. The two are reported separately only if there are enough natural failures.
- At most 90 failures from 72 tasks, so effects of a few points will not show. The pilot cannot settle H1-H4.
- The controlled-accuracy analysis assumes wrong guesses are spread evenly over steps.

## Go or no-go

Go on to the main study only if:

- at least 80% of clean runs succeed
- at least 10 failures were studied in each domain
- at least 80% of clean runs reach an answer
- before the study, at least 80% of 48 fault-free practice tasks are solved, and 60% in each domain
- at most 10% of steps are invalid
- at least 80% of diagnoses are readable
- a hand check of 20 failed runs finds no wrongly scored success

## Main study

| Requested area | Plan |
| --- | --- |
| Mathematical reasoning | GSM8K- or MATH-style problems with tools |
| Scientific question answering | A public science QA set with retrieval |
| Coding agents | Repair tasks with unit tests in a sandbox |
| Tool-assisted reasoning, planning | Existing agent benchmarks that can be reset |
| Conflicting or corrupted tools | Injected and natural faults |
| Shifts and unseen tasks | Whole domains, models and task lengths held out |
| Proceed, reconsider, clarify, abstain | Clarify needs tasks with missing information; add after the pilot |
| Multilingual | One generalization experiment |

Use at least two model families. Set the sample size from pilot variance. Reproduce EDGAR-style control and value-based verification as baselines.
