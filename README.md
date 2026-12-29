<p align="center"><img src="assets/banner.png" alt="Beyond Confidence: Adaptive Verification and Error Recovery in Autonomous LLM Agents. Ilgiz Satkynov, Cohere Labs Community" width="100%"></p>

<p align="center">
<a href="paper/research_paper.pdf"><b>Paper</b></a> ·
<a href="paper/supplementary_material.pdf"><b>Supplement</b></a> ·
<a href="poster/poster_A0_landscape.pdf"><b>A0 poster</b></a> ·
<a href="poster/poster_linkedin.png"><b>LinkedIn poster</b></a> ·
<a href="notebooks/run_pilot.ipynb"><b>Run the pilot</b></a> ·
<a href="#citation"><b>Cite</b></a>
</p>

> **Status, 29 December 2026: the full experiment is complete.** With Qwen3-14B, restarting beats trusting the model's own diagnosis. The experiment was run twice, because a note given to the agent was faulty in the first run. The paper reports both runs, and the [decision log](docs/DECISION_LOG.md) records every change. The posters show an earlier design and will be replaced.

## When an agent fails, should it diagnose or just restart?

An autonomous agent that fails partway through a task can start again. Or it can first spend tokens to find the step that went wrong. Recent methods find that step more and more accurately. This project asks what the accuracy is worth.

![A failed six-step run and three ways to recover](figures/fig1_overview.png)

## Objectives

1. Measure how recovery depends on the accuracy of a diagnosis, with its price included.
2. Separate the benefit of saved work from the benefit of guidance.
3. Compare every method with simple restarts that cost the same.
4. Test a policy that buys a diagnosis only when it is worth it.

## What the decision model shows

These are calculations with assumed inputs, not measurements.

| Case | Accuracy a diagnosis needs to match a restart |
| --- | ---: |
| 6 short steps, guidance adds nothing | 97% |
| 6 short steps, guidance adds 20 points of success | 56% |
| 20 long steps, guidance adds nothing | 68% |
| 20 long steps, guidance adds 20 points of success | 33% |

**Accuracy alone does not settle it.** At 50% accuracy, trusting the named step gains 2.3 points over a restart when mistakes are spread evenly. It loses 7.6 points when they fall after the true fault.

![Utility against accuracy for three patterns of mistakes](figures/fig5_error_patterns.png)

## Method

![Experiment pipeline](figures/fig2_pipeline.png)

Each failed run is resumed from every step. All policies are then compared on the same recorded branches, and any locator of a chosen accuracy can be replayed.

![Candidate policy](figures/fig3_policy.png)

## Experimental results

**Restart, unless the diagnosis is accurate.** Measured on 90 failed runs of Qwen3-14B, with 95% intervals from resampling tasks. Details are in the [paper](paper/research_paper.pdf), Section 7, and in [`results/second_run/`](results/second_run/).

![Value of a diagnosis by accuracy, recovery success by note, and what the model blames](figures/fig7_main_result.png)

| Finding | Result |
| --- | ---: |
| Trusting the model's own diagnosis, against warned restarts of equal cost | −10.4 points [−18.5, −2.3] |
| The model names the faulty step (chance: 14%) | 3.6% [0, 8] |
| Accuracy at which a diagnosis breaks even with a restart | 57% [33, 89] |
| Gain of a perfect diagnosis over a restart, price included | +17.4 points [+3.7, +31.6] |
| One-time fault: success with no note, and with a pointer to the step | 98% and 60% |
| Repeating fault: success with no note, and with a pointer to the step | 0% and 66% |

The candidate policy, which buys a diagnosis only when it seems worth it, was 8.8 points worse than a plain restart. These results come from one model on short synthetic tasks.

## Reproduce

**Tests and analysis** need Python 3.10 or newer and no GPU:

```bash
pip install -e ".[dev]"
pytest
recoverlab run --config configs/mock.yaml --out runs/mock-check   # software test, never a result
```

**The pilot** needs a GPU with about 12 GB of memory, or a hosted model. Open [`notebooks/run_pilot.ipynb`](notebooks/run_pilot.ipynb) in a GPU notebook, or follow the [pilot guide](docs/PILOT_GUIDE.md).

**Figures, paper and posters:**

```bash
python figures/make_figures.py
paper/build.sh
poster/build.sh
```

## Repository

| Folder | Contents |
| --- | --- |
| [`paper/`](paper/) | Paper and supplement in PDF and LaTeX, bibliography |
| [`poster/`](poster/) | A0 landscape and LinkedIn posters, with editable sources |
| [`figures/`](figures/) | Diagrams and charts in PDF, SVG and PNG, with their code |
| [`results/`](results/) | Decision-model tables and both full runs |
| [`docs/`](docs/) | [Protocol](docs/PROTOCOL.md), [novelty analysis](docs/NOVELTY.md), [pilot guide](docs/PILOT_GUIDE.md), [decision log](docs/DECISION_LOG.md), [branding](docs/BRANDING.md) |
| `src/`, `tests/`, `configs/` | Experiment software |

## Citation

```bibtex
@misc{satkynov2026beyondconfidence,
  title  = {Beyond Confidence: Adaptive Verification and Error Recovery in Autonomous {LLM} Agents},
  author = {Satkynov, Ilgiz},
  year   = {2026},
  note   = {Working manuscript. Cohere Labs Community},
  url    = {https://github.com/satkynovilgiz/beyond-confidence}
}
```

## Author and acknowledgements

**Ilgiz Satkynov**, Cohere Labs Community. The affiliation describes community membership. It does not imply endorsement, employment, funding or review by Cohere or Cohere Labs.

**AI assistance:** Claude, by Anthropic, assisted with the literature search, decision model, protocol, code, figures and drafting. The author set the direction and is responsible for the work. See the [decision log](docs/DECISION_LOG.md).

Code is released under [Apache-2.0](LICENSE).
