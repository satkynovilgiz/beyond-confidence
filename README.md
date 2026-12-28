# Beyond Confidence: Adaptive Verification and Error Recovery in Autonomous LLM Agents

Ilgiz Satkynov, Cohere Labs Community

**Status: pilot not yet run. This repository contains no experimental results.**

When an agent fails partway through a task, it can restart, go back to an earlier step, or first pay for a diagnosis of where things went wrong. This project asks **when finding the faulty step is worth its cost**, compared with restarting for the same number of tokens.

"Cohere Labs Community" describes community affiliation. It does not imply endorsement, employment, funding or peer review.

## Quick start

Python 3.10 or newer. No GPU is needed for the tests.

```bash
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
recoverlab run --config configs/mock.yaml --out runs/mock-check
recoverlab analyze runs/mock-check                   # stamped MOCK, never a result
```

For the real pilot, follow [docs/PILOT_GUIDE.md](docs/PILOT_GUIDE.md).

## How it works

1. An agent attempts maths, science and planning tasks with tools. Some tool results are silently wrong.
2. Every failed run is diagnosed once: the model states how likely each step is to be the cause.
3. The run is then resumed from **every** step, with and without a pointer to the suspected step, and restarted from scratch several times.
4. All recovery policies are compared on these same recorded branches, with the diagnosis price included.

| Path | Contents |
| --- | --- |
| `src/recoverlab/envs.py` | Tasks, tools, silent faults, exact checks and state replay |
| `src/recoverlab/agent.py` | Agent loop, prompts, diagnosis and branching |
| `src/recoverlab/runner.py` | Resumable, limited, parallel data collection |
| `src/recoverlab/policies.py` | Baselines, the candidate method and cost accounting |
| `src/recoverlab/theory.py` | Break-even model for diagnosis |
| `src/recoverlab/analyze.py` | Metrics, intervals and report |
| `docs/` | Novelty, protocol, pilot guide and decision log |

## Safeguards

- Mock runs need `mock` in the folder name, and their reports carry a warning.
- Correct answers and fault positions are never sent to a real model.
- Runs stop at a call and token limit and resume without paying twice.
- Analysis refuses files that were edited after the run.
- All tools are simulated. The calculator accepts arithmetic only.

## Licence

Apache-2.0.
