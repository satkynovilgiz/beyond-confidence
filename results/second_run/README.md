# Second full run, 29 December 2026: the run reported in the paper

Qwen3-14B (4-bit), 90 failed runs, 36,799 calls, software version 0.6.0. Each note now appears once, at the resume point.

| File | Contents |
| --- | --- |
| `report.md`, `metrics.json` | All measured numbers, as tables and as data |
| `runs.jsonl` | The 360 first attempts, step by step |
| `recoveries.jsonl.gz` | The diagnosis and every recovery attempt of the 90 failures |
| `manifest.json` | Settings, versions and checksums |

`python scripts/reproduce.py --figures` recomputes the numbers and redraws the figures.
