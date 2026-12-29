# Pilot report

> Feasibility study. It cannot settle the hypotheses.

Model: `Qwen/Qwen3-14B-AWQ`. 46,238 calls, 45,646,713 tokens. 90 of 274 failed runs studied. Brackets are 95% intervals from resampling tasks.

## First attempts

| Domain and condition | Runs | Success | Answered | Fault fired | Invalid steps |
| --- | --- | --- | --- | --- | --- |
| math, clean | 24 | 96% | 100% | 0% | 0% |
| math, faulted | 96 | 2% | 99% | 99% | 0% |
| planning, clean | 24 | 92% | 96% | 0% | 0% |
| planning, faulted | 96 | 16% | 41% | 99% | 0% |
| science, clean | 24 | 100% | 100% | 0% | 0% |
| science, faulted | 96 | 0% | 100% | 98% | 0% |

## Checks

| Check | Value | Rule | |
| --- | --- | --- | --- |
| Fault-free runs that reach an answer | 0.99 | >= 0.8 | pass |
| Fault-free runs that succeed | 0.96 | >= 0.8 | pass |
| Steps that are not valid JSON | 0.00 | <= 0.1 | pass |
| Diagnoses that can be read | 1.00 | >= 0.8 | pass |
| Failures studied: math | 30.00 | >= 10 | pass |
| Failures studied: planning | 30.00 | >= 10 | pass |
| Failures studied: science | 30.00 | >= 10 | pass |

## Does the model find the faulty step?

On 86 injected faults the most likely step was right 2.3 [0.0, 5.9]% of the time. Chance is 13.3%, and always naming the most common position scores 25.6%. A diagnosis cost 799 tokens, 18% of a restart. 100% of diagnoses were readable.

## How accurate must a diagnosis be?

| Locator accuracy | Success % | Tokens | Utility minus restart (points) |
| --- | --- | --- | --- |
| 0% | 3.0 [1.3, 5.1] | 13763 | -61.5 [-71.4, -51.3] |
| 25% | 6.3 [3.7, 9.4] | 13242 | -57.1 [-67.6, -46.2] |
| 50% | 9.7 [5.6, 14.2] | 12722 | -52.7 [-64.1, -40.5] |
| 75% | 13.0 [7.3, 19.3] | 12201 | -48.4 [-61.1, -34.6] |
| 100% | 16.3 [9.1, 24.4] | 11680 | -44.0 [-58.1, -28.7] |

Break-even accuracy: not reached; even a perfect locator did not beat a restart.

| Break-even accuracy | Failures | Mean steps | Estimate | 95% interval | Resamples where it never pays |
| --- | --- | --- | --- | --- | --- |
| all | 86 | 7.2 | never pays | 100% to 100% | 100% |
| clean run succeeded | 82 | 7.2 | never pays | 100% to 100% | 100% |
| shorter runs | 52 | 5.4 | never pays | 100% to 100% | 100% |
| longer runs | 34 | 10.1 | never pays | 100% to 100% | 98% |
| token value 0.0 | 86 | 7.2 | never pays | 100% to 100% | 100% |
| token value 0.005 | 86 | 7.2 | never pays | 100% to 100% | 100% |
| token value 0.01 | 86 | 7.2 | never pays | 100% to 100% | 100% |
| token value 0.02 | 86 | 7.2 | never pays | 100% to 100% | 100% |
| token value 0.05 | 86 | 7.2 | never pays | 100% to 100% | 100% |
| token value 0.1 | 86 | 7.2 | never pays | 100% to 100% | 100% |

## Planned comparisons

Points, paired within failures. Only the first is primary; the others are exploratory and unadjusted.

| Comparison | Difference | Failures |
| --- | --- | --- |
| primary: diagnose and trust, minus warned restarts at equal cost | -26.2 [-35.4, -17.0] | 90 |
| H2: warning, at the true fault | +0.4 [-10.3, +10.4] | 86 |
| H2: naming the step, beyond the warning | -31.8 [-42.2, -20.0] | 86 |
| H2: value of the work saved | +1.4 [+0.9, +1.9] | 86 |
| H4: candidate minus always diagnosing | +1.4 [+0.3, +2.9] | 90 |
| H4: candidate minus never diagnosing | -0.3 [-0.5, -0.2] | 90 |

## Why recovery attempts failed

| Note given | Attempts | Failed | Fault kept | Fault returned | Out of steps | New error |
| --- | --- | --- | --- | --- | --- | --- |
| plain | 1652 | 1174 | 677 | 450 | 17 | 30 |
| flagged | 1292 | 1225 | 697 | 134 | 387 | 7 |
| generic | 1652 | 1046 | 476 | 304 | 139 | 127 |
| reconsider | 180 | 150 | 143 | 0 | 6 | 1 |

## Success by resume point (injected faults)

| Fault, resume point, note | Success % | Cells |
| --- | --- | --- |
| persistent, fault kept, flagged | 3.6 [1.0, 6.7] | 182 |
| persistent, fault kept, generic | 40.1 [28.3, 51.8] | 182 |
| persistent, fault kept, plain | 0.5 [0.0, 1.3] | 182 |
| persistent, fault removed, flagged | 2.1 [0.0, 4.8] | 97 |
| persistent, fault removed, generic | 25.4 [17.6, 33.5] | 97 |
| persistent, fault removed, plain | 0.3 [0.0, 1.1] | 97 |
| persistent, just before fault, flagged | 21.6 [10.0, 34.8] | 44 |
| persistent, just before fault, generic | 29.5 [18.3, 40.9] | 44 |
| persistent, just before fault, plain | 0.0 [0.0, 0.0] | 44 |
| transient, fault kept, flagged | 1.1 [0.0, 3.0] | 175 |
| transient, fault kept, generic | 26.3 [17.3, 36.1] | 175 |
| transient, fault kept, plain | 10.0 [3.8, 16.4] | 175 |
| transient, fault removed, flagged | 7.8 [2.2, 14.7] | 83 |
| transient, fault removed, generic | 62.7 [51.2, 73.4] | 83 |
| transient, fault removed, plain | 97.0 [93.3, 99.3] | 83 |
| transient, just before fault, flagged | 10.7 [3.6, 20.2] | 42 |
| transient, just before fault, generic | 67.5 [54.5, 79.1] | 42 |
| transient, just before fault, plain | 97.6 [94.4, 99.6] | 42 |

## Policies

Utility is success minus 0.02 per 1,000 tokens.

| Policy | Failures | Success % | Tokens | Diagnosed | Utility minus restart | Success minus restarts at same cost | Success minus warned restarts at same cost |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Stop (abstain) | 90 | 0.0 [0.0, 0.0] | 0 | 0% | -38.5 [-48.0, -29.1] | n/a | n/a |
| Restart | 90 | 47.8 [38.7, 56.9] | 4641 | 0% | +0.0 [+0.0, +0.0] | +0.7 [+0.3, +1.1] | +28.7 [+20.6, +37.1] |
| Restart with a general warning | 90 | 32.2 [24.3, 40.6] | 7897 | 0% | -22.1 [-31.6, -12.8] | -17.4 [-26.9, -8.2] | +0.5 [-0.4, +1.3] |
| Keep everything, reconsider | 90 | 16.7 [11.2, 22.7] | 12766 | 0% | -47.4 [-57.9, -36.3] | -29.3 [-41.0, -17.6] | -18.9 [-29.6, -8.3] |
| Redo last step | 90 | 10.6 [5.2, 16.5] | 5385 | 0% | -38.7 [-48.4, -29.1] | -13.9 [-21.7, -6.7] | -4.2 [-12.4, +3.8] |
| Diagnose, most likely step | 90 | 11.1 [7.0, 15.5] | 12924 | 100% | -53.2 [-63.7, -42.4] | -37.8 [-48.5, -26.9] | -26.2 [-35.4, -17.0] |
| Diagnose, 80% coverage | 90 | 11.1 [7.0, 15.5] | 12924 | 100% | -53.2 [-63.7, -42.4] | -37.8 [-48.5, -26.9] | -26.2 [-35.4, -17.0] |
| Learned value, no diagnosis | 90 | 39.1 [29.5, 48.7] | 9059 | 0% | -17.5 [-29.5, -5.9] | -10.0 [-21.9, +1.6] | +5.9 [-0.7, +13.2] |
| Learned value, always diagnose | 90 | 39.1 [29.5, 48.6] | 9932 | 100% | -19.3 [-31.6, -7.6] | -11.2 [-23.1, +0.5] | +3.5 [-3.2, +11.1] |
| Learned value, diagnosis bought when worth it (candidate) | 90 | 39.1 [29.5, 48.7] | 9227 | 24% | -17.9 [-29.9, -6.2] | -10.2 [-22.2, +1.3] | +5.4 [-1.1, +12.8] |
| True fault step (injected faults only) | 86 | 16.3 [9.1, 24.4] | 10875 | 0% | -42.4 [-56.5, -27.0] | -31.7 [-45.1, -16.9] | -20.8 [-34.2, -6.3] |
| Best action per failure (reference) | 90 | 67.0 [59.1, 75.0] | 5325 | 0% | +17.9 [+9.2, +26.3] | n/a | n/a |

## Policies on a domain not used for training

Utility is success minus 0.02 per 1,000 tokens.

| Policy | Failures | Success % | Tokens | Diagnosed | Utility minus restart | Success minus restarts at same cost | Success minus warned restarts at same cost |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Stop (abstain) | 90 | 0.0 [0.0, 0.0] | 0 | 0% | -38.5 [-48.0, -29.1] | n/a | n/a |
| Restart | 90 | 47.8 [38.7, 56.9] | 4641 | 0% | +0.0 [+0.0, +0.0] | +0.7 [+0.3, +1.1] | +28.7 [+20.6, +37.1] |
| Restart with a general warning | 90 | 32.2 [24.3, 40.6] | 7897 | 0% | -22.1 [-31.6, -12.8] | -17.4 [-26.9, -8.2] | +0.5 [-0.4, +1.3] |
| Keep everything, reconsider | 90 | 16.7 [11.2, 22.7] | 12766 | 0% | -47.4 [-57.9, -36.3] | -29.3 [-41.0, -17.6] | -18.9 [-29.6, -8.3] |
| Redo last step | 90 | 10.6 [5.2, 16.5] | 5385 | 0% | -38.7 [-48.4, -29.1] | -13.9 [-21.7, -6.7] | -4.2 [-12.4, +3.8] |
| Diagnose, most likely step | 90 | 11.1 [7.0, 15.5] | 12924 | 100% | -53.2 [-63.7, -42.4] | -37.8 [-48.5, -26.9] | -26.2 [-35.4, -17.0] |
| Diagnose, 80% coverage | 90 | 11.1 [7.0, 15.5] | 12924 | 100% | -53.2 [-63.7, -42.4] | -37.8 [-48.5, -26.9] | -26.2 [-35.4, -17.0] |
| Learned value, no diagnosis | 90 | 18.7 [12.1, 25.2] | 9078 | 0% | -37.9 [-46.4, -29.6] | -28.4 [-36.7, -19.9] | -10.9 [-19.4, -3.0] |
| Learned value, always diagnose | 90 | 20.9 [14.3, 27.5] | 10055 | 100% | -37.7 [-46.3, -29.1] | -28.1 [-36.9, -19.2] | -11.2 [-19.9, -3.0] |
| Learned value, diagnosis bought when worth it (candidate) | 90 | 18.7 [12.1, 25.2] | 9097 | 3% | -38.0 [-46.5, -29.6] | -28.4 [-36.7, -19.9] | -10.9 [-19.4, -3.0] |
| True fault step (injected faults only) | 86 | 16.3 [9.1, 24.4] | 10875 | 0% | -42.4 [-56.5, -27.0] | -31.7 [-45.1, -16.9] | -20.8 [-34.2, -6.3] |
| Best action per failure (reference) | 90 | 67.0 [59.1, 75.0] | 5325 | 0% | +17.9 [+9.2, +26.3] | n/a | n/a |
