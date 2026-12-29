# Second full run, 29 December 2026: the run reported in the paper

Qwen3-14B (4-bit), 90 failed runs, 36,799 calls, software version 0.6.0. Each note now appears once, at the resume point. `runs.jsonl` holds the 360 first attempts and `recoveries.jsonl.gz` every recovery attempt.

To redraw the main figure, unpack `recoveries.jsonl.gz` in this folder and run `python figures/fig7_main_result.py results/second_run`.
