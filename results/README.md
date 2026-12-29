# Results

| Folder | Contents |
| --- | --- |
| [`second_run/`](second_run/) | **The run reported in the paper.** 90 failures, 36,799 calls, software version 0.6.0 |
| [`first_run/`](first_run/) | The first full run. Its notes were faulty, so its pointer comparisons are not interpreted |
| [`theory/`](theory/) | Decision-model tables. These are calculations with assumed inputs, not measurements |

Run `python scripts/reproduce.py` from the project folder to recompute the published numbers from the recorded data.
