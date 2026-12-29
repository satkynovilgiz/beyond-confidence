# Pilot report

> Feasibility study. It cannot settle the hypotheses.

Model: `Qwen/Qwen3-14B-AWQ`. 36,799 calls, 34,226,209 tokens. 90 of 272 failed runs studied. Brackets are 95% intervals from resampling tasks.

## First attempts

| Domain and condition | Runs | Success | Answered | Fault fired | Invalid steps |
| --- | --- | --- | --- | --- | --- |
| math, clean | 24 | 96% | 100% | 0% | 0% |
| math, faulted | 96 | 3% | 100% | 99% | 0% |
| planning, clean | 24 | 88% | 88% | 0% | 0% |
| planning, faulted | 96 | 18% | 43% | 100% | 0% |
| science, clean | 24 | 100% | 100% | 0% | 0% |
| science, faulted | 96 | 0% | 100% | 98% | 0% |

## Checks

| Check | Value | Rule | |
| --- | --- | --- | --- |
| Fault-free runs that reach an answer | 0.96 | >= 0.8 | pass |
| Fault-free runs that succeed | 0.94 | >= 0.8 | pass |
| Steps that are not valid JSON | 0.00 | <= 0.1 | pass |
| Diagnoses that can be read | 1.00 | >= 0.8 | pass |
| Failures studied: math | 30.00 | >= 10 | pass |
| Failures studied: planning | 30.00 | >= 10 | pass |
| Failures studied: science | 30.00 | >= 10 | pass |

## Does the model find the faulty step?

On 84 injected faults the most likely step was right 3.6 [0.0, 7.7]% of the time. Chance is 13.7%, and always naming the most common position scores 25.0%. A diagnosis cost 793 tokens, 18% of a restart. 100% of diagnoses were readable.

## How accurate must a diagnosis be?

| Locator accuracy | Success % | Tokens | Utility minus restart (points) |
| --- | --- | --- | --- |
| 0% | 25.2 [19.2, 31.5] | 6172 | -23.0 [-32.5, -14.2] |
| 25% | 34.7 [28.6, 40.6] | 5862 | -12.9 [-23.0, -3.5] |
| 50% | 44.1 [37.5, 50.6] | 5551 | -2.8 [-13.5, +8.0] |
| 75% | 53.6 [45.7, 61.3] | 5241 | +7.3 [-4.9, +19.9] |
| 100% | 63.1 [53.2, 72.4] | 4930 | +17.4 [+3.7, +31.6] |

Break-even accuracy: 57%.

| Break-even accuracy | Failures | Mean steps | Estimate | 95% interval | Resamples where it never pays |
| --- | --- | --- | --- | --- | --- |
| all | 84 | 7.0 | 57% | 33% to 89% | 1% |
| clean run succeeded | 80 | 6.9 | 63% | 35% to 100% | 4% |
| shorter runs | 54 | 5.4 | 67% | 39% to 100% | 6% |
| longer runs | 30 | 9.9 | 38% | 0% to 100% | 3% |
| token value 0.0 | 84 | 7.0 | 53% | 27% to 86% | 1% |
| token value 0.005 | 84 | 7.0 | 54% | 29% to 86% | 1% |
| token value 0.01 | 84 | 7.0 | 55% | 30% to 87% | 1% |
| token value 0.02 | 84 | 7.0 | 57% | 33% to 89% | 1% |
| token value 0.05 | 84 | 7.0 | 62% | 39% to 94% | 1% |
| token value 0.1 | 84 | 7.0 | 69% | 47% to 100% | 3% |

## Planned comparisons

Points, paired within failures. Only the first is primary; the others are exploratory and unadjusted.

| Comparison | Difference | Failures |
| --- | --- | --- |
| primary: diagnose and trust, minus warned restarts at equal cost | -10.4 [-18.5, -2.3] | 90 |
| H2: warning, at the true fault | +11.5 [+4.6, +18.0] | 84 |
| H2: naming the step, beyond the warning | +5.2 [-7.2, +17.6] | 84 |
| H2: value of the work saved | +1.5 [+1.1, +2.0] | 84 |
| H4: candidate minus always diagnosing | +1.3 [+1.1, +1.5] | 90 |
| H4: candidate minus never diagnosing | +0.4 [-0.3, +1.5] | 90 |

## Why recovery attempts failed

| Note given | Attempts | Failed | Fault kept | Fault returned | Out of steps | New error |
| --- | --- | --- | --- | --- | --- | --- |
| plain | 1632 | 1173 | 641 | 453 | 44 | 35 |
| flagged | 1272 | 844 | 530 | 146 | 88 | 80 |
| generic | 1632 | 927 | 447 | 370 | 62 | 48 |
| reconsider | 180 | 121 | 115 | 0 | 5 | 1 |

## Success by resume point (injected faults)

| Fault, resume point, note | Success % | Cells |
| --- | --- | --- |
| persistent, fault kept, flagged | 28.3 [15.3, 40.9] | 182 |
| persistent, fault kept, generic | 36.0 [25.1, 47.2] | 182 |
| persistent, fault kept, plain | 0.5 [0.0, 1.3] | 182 |
| persistent, fault removed, flagged | 12.4 [5.3, 20.7] | 97 |
| persistent, fault removed, generic | 11.7 [6.3, 17.0] | 97 |
| persistent, fault removed, plain | 0.3 [0.0, 1.1] | 97 |
| persistent, just before fault, flagged | 65.9 [53.5, 77.3] | 44 |
| persistent, just before fault, generic | 27.3 [17.1, 37.5] | 44 |
| persistent, just before fault, plain | 0.0 [0.0, 0.0] | 44 |
| transient, fault kept, flagged | 10.3 [2.9, 17.3] | 150 |
| transient, fault kept, generic | 28.7 [22.1, 35.2] | 150 |
| transient, fault kept, plain | 7.0 [2.1, 11.6] | 150 |
| transient, fault removed, flagged | 83.6 [75.0, 91.1] | 73 |
| transient, fault removed, generic | 90.6 [84.8, 95.8] | 73 |
| transient, fault removed, plain | 98.2 [96.4, 99.4] | 73 |
| transient, just before fault, flagged | 60.0 [45.9, 73.1] | 40 |
| transient, just before fault, generic | 91.7 [84.2, 97.2] | 40 |
| transient, just before fault, plain | 97.5 [94.7, 99.6] | 40 |

## Policies

Utility is success minus 0.02 per 1,000 tokens.

| Policy | Failures | Success % | Tokens | Diagnosed | Utility minus restart | Success minus restarts at same cost | Success minus warned restarts at same cost |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Stop (abstain) | 90 | 0.0 [0.0, 0.0] | 0 | 0% | -37.8 [-47.6, -28.2] | n/a | n/a |
| Restart | 90 | 47.2 [38.1, 56.6] | 4698 | 0% | +0.0 [+0.0, +0.0] | +0.8 [+0.4, +1.1] | +9.0 [+4.3, +13.7] |
| Restart with a general warning | 90 | 51.1 [42.4, 59.8] | 6203 | 0% | +0.9 [-3.4, +5.1] | +3.3 [-0.8, +7.3] | +1.4 [+0.8, +2.1] |
| Keep everything, reconsider | 90 | 32.8 [24.1, 41.4] | 8399 | 0% | -21.8 [-32.8, -11.5] | -9.6 [-19.5, +0.1] | -10.1 [-20.0, +0.4] |
| Redo last step | 90 | 13.3 [7.5, 19.5] | 5332 | 0% | -35.2 [-45.7, -25.3] | -10.2 [-18.0, -2.7] | -8.4 [-16.2, -0.8] |
| Diagnose, most likely step | 90 | 33.3 [25.8, 40.9] | 8025 | 100% | -20.5 [-30.6, -11.6] | -10.9 [-19.8, -2.8] | -10.4 [-18.5, -2.3] |
| Diagnose, 80% coverage | 90 | 33.3 [25.8, 40.9] | 8025 | 100% | -20.5 [-30.6, -11.6] | -10.9 [-19.8, -2.8] | -10.4 [-18.5, -2.3] |
| Learned value, no diagnosis | 90 | 45.9 [36.6, 55.6] | 8674 | 0% | -9.2 [-17.3, -2.7] | -3.2 [-9.7, +2.5] | -6.4 [-13.0, -0.7] |
| Learned value, always diagnose | 90 | 46.1 [36.7, 55.8] | 9228 | 100% | -10.2 [-18.5, -3.4] | -3.5 [-10.0, +2.2] | -7.6 [-14.3, -1.9] |
| Learned value, diagnosis bought when worth it (candidate) | 90 | 46.1 [36.7, 55.8] | 8567 | 13% | -8.8 [-17.1, -2.1] | -3.1 [-9.6, +2.7] | -6.2 [-12.9, -0.6] |
| True fault step (injected faults only) | 84 | 63.1 [53.2, 72.4] | 4149 | 0% | +18.9 [+5.3, +33.2] | +25.6 [+11.7, +39.3] | +30.9 [+18.4, +43.2] |
| Best action per failure (reference) | 90 | 78.5 [70.7, 85.8] | 3964 | 0% | +32.8 [+23.0, +42.8] | n/a | n/a |

## Policies on a domain not used for training

Utility is success minus 0.02 per 1,000 tokens.

| Policy | Failures | Success % | Tokens | Diagnosed | Utility minus restart | Success minus restarts at same cost | Success minus warned restarts at same cost |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Stop (abstain) | 90 | 0.0 [0.0, 0.0] | 0 | 0% | -37.8 [-47.6, -28.2] | n/a | n/a |
| Restart | 90 | 47.2 [38.1, 56.6] | 4698 | 0% | +0.0 [+0.0, +0.0] | +0.8 [+0.4, +1.1] | +9.0 [+4.3, +13.7] |
| Restart with a general warning | 90 | 51.1 [42.4, 59.8] | 6203 | 0% | +0.9 [-3.4, +5.1] | +3.3 [-0.8, +7.3] | +1.4 [+0.8, +2.1] |
| Keep everything, reconsider | 90 | 32.8 [24.1, 41.4] | 8399 | 0% | -21.8 [-32.8, -11.5] | -9.6 [-19.5, +0.1] | -10.1 [-20.0, +0.4] |
| Redo last step | 90 | 13.3 [7.5, 19.5] | 5332 | 0% | -35.2 [-45.7, -25.3] | -10.2 [-18.0, -2.7] | -8.4 [-16.2, -0.8] |
| Diagnose, most likely step | 90 | 33.3 [25.8, 40.9] | 8025 | 100% | -20.5 [-30.6, -11.6] | -10.9 [-19.8, -2.8] | -10.4 [-18.5, -2.3] |
| Diagnose, 80% coverage | 90 | 33.3 [25.8, 40.9] | 8025 | 100% | -20.5 [-30.6, -11.6] | -10.9 [-19.8, -2.8] | -10.4 [-18.5, -2.3] |
| Learned value, no diagnosis | 90 | 45.9 [36.6, 55.6] | 8674 | 0% | -9.2 [-17.3, -2.7] | -3.2 [-9.7, +2.5] | -6.4 [-13.0, -0.7] |
| Learned value, always diagnose | 90 | 45.9 [36.6, 55.6] | 9391 | 100% | -10.7 [-18.9, -4.1] | -3.7 [-10.1, +1.9] | -8.1 [-14.8, -2.4] |
| Learned value, diagnosis bought when worth it (candidate) | 90 | 45.9 [36.6, 55.6] | 8674 | 0% | -9.2 [-17.3, -2.7] | -3.2 [-9.7, +2.5] | -6.4 [-13.0, -0.7] |
| True fault step (injected faults only) | 84 | 63.1 [53.2, 72.4] | 4149 | 0% | +18.9 [+5.3, +33.2] | +25.6 [+11.7, +39.3] | +30.9 [+18.4, +43.2] |
| Best action per failure (reference) | 90 | 78.5 [70.7, 85.8] | 3964 | 0% | +32.8 [+23.0, +42.8] | n/a | n/a |
