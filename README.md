<p align="center"><img src="assets/banner.png" alt="Beyond Confidence: Adaptive Verification and Error Recovery in Autonomous LLM Agents. Ilgiz Satkynov, Cohere Labs Community" width="100%"></p>

<p align="center">
<a href="paper/research_paper.pdf"><b>Paper</b></a> ·
<a href="paper/supplementary_material.pdf"><b>Supplement</b></a> ·
<a href="poster/poster_A0_landscape.pdf"><b>A0 poster</b></a> ·
<a href="poster/poster_linkedin.png"><b>LinkedIn poster</b></a> ·
<a href="notebooks/run_pilot.ipynb"><b>Run the pilot</b></a> ·
<a href="#citation"><b>Cite</b></a>
</p>

> **Status, 28 December 2026: a model has passed validation.** The decision model and the experiment software are complete. Before the full experiment, a model must solve at least 80% of tasks that contain no fault. Qwen3-14B (4-bit) solved 45 of 48 held-out tasks (94%), with task wording that states the procedure. The full experiment has **not been run**, and this repository contains no experimental results. The [decision log](docs/DECISION_LOG.md) records every change. The posters show an earlier design and will be replaced.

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

**None yet.** When the pilot is complete, its tables and figures will be generated from the recorded run and placed in [`results/`](results/). Mock and partial runs are refused by the reporting scripts.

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
| [`results/`](results/) | Decision-model tables; experimental results when available |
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
