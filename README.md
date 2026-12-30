<p align="center"><img src="assets/banner.png" alt="Beyond Confidence: Adaptive Verification and Error Recovery in Autonomous LLM Agents. Ilgiz Satkynov, Cohere Labs Community" width="100%"></p>

<p align="center">
<a href="paper/research_paper.pdf"><b>Paper</b></a> &nbsp;·&nbsp;
<a href="paper/supplementary_material.pdf"><b>Supplement</b></a> &nbsp;·&nbsp;
<a href="poster/poster_A0_landscape.pdf"><b>Poster</b></a> &nbsp;·&nbsp;
<a href="results/second_run/"><b>Data</b></a> &nbsp;·&nbsp;
<a href="#reproduce"><b>Reproduce</b></a> &nbsp;·&nbsp;
<a href="#citation"><b>Cite</b></a>
</p>

<h3 align="center">After an agent fails, when is it worth paying to find the faulty step, instead of simply starting again?</h3>

An agent that fails partway through a task can restart. Or it can first spend tokens on a diagnosis, keep the good steps, and redo the rest. We measured both on recorded failures of Qwen3-14B, with every token counted.

**Answer: restart, unless the diagnosis is accurate.** The model's own diagnosis was almost never right, and trusting it did worse than restarting. An accurate one would have paid for itself.

<table>
<tr>
<td align="center" width="25%"><h2>3.6%</h2>of the model's diagnoses named the faulty step.<br><sub>Chance: 13.7%</sub></td>
<td align="center" width="25%"><h2>−10.4</h2>points of success from trusting them, against warned restarts of equal cost.<br><sub>95% interval −18.5 to −2.3</sub></td>
<td align="center" width="25%"><h2>57%</h2>accuracy is needed for a diagnosis to match a restart.<br><sub>95% interval 33 to 89</sub></td>
<td align="center" width="25%"><h2>+17.4</h2>points of utility from a perfect diagnosis, price included.<br><sub>95% interval 3.7 to 31.6</sub></td>
</tr>
</table>

> [!NOTE]
> This is a preprint and has not been peer reviewed. The results come from one model on 72 short synthetic tasks with injected faults.

[Results](#results) · [Poster](#poster) · [Method](#method) · [Architecture](#architecture) · [Reproduce](#reproduce) · [Repository](#repository) · [Limitations](#limitations) · [Citation](#citation)

## Results

### The value of a diagnosis depends on its accuracy, and on the kind of fault

![Left: the gain of a diagnosis rises with its accuracy and equals a restart at 57%; this model was right 3.6% of the time. Right: recovery success for one-time and repeating faults, by the help given.](figures/readme_results.png)

- **Accuracy.** A diagnosis that is always wrong loses 23 points against a restart. One that is always right gains 17.
- **Fault.** After a one-time fault, repeating the step without any note works in 98% of attempts, and a pointer to the step lowers that to 60%. After a repeating fault, no note never works, and a pointer raises success to 66%.
- **Blame.** In 61 of 84 cases the model said that every step was right and only the final answer was wrong.

### No usable policy clearly beat a restart

![Utility of seven recovery policies compared with a restart, with 95% intervals, success rates and tokens](figures/fig8_policies.png)

<sub>Utility is success minus 0.02 for every 1,000 tokens. *A reference that is told the true faulty step for free, on the 84 failures where it is known. The other rows use all 90.</sub>

<details>
<summary><b>The four hypotheses</b></summary>

| | Prediction | Outcome |
| --- | --- | --- |
| H1 | The accuracy needed depends on task length and price | Not settled: 38% on longer runs and 67% on shorter ones, with wide intervals |
| H2 | The benefit comes from guidance more than from saved work | Partly supported: a warning added 11.5 points and saved work 1.5; naming the step added 5.2, which is not clearly above zero |
| H3 | Warned restarts match a diagnosis at equal cost | Supported: they beat it |
| H4 | Buying a diagnosis selectively beats always or never buying one | Not supported |

Only the primary comparison (−10.4 points) was planned as a test. The rest is exploratory.
</details>

<details>
<summary><b>Why the experiment was run twice</b></summary>

In the first full run, our software repeated each note at every later step instead of once. That made the pointer misleading. We corrected this after seeing the results, changed nothing else, and ran the study again. The paper reports the second run and describes the first. The primary comparison was −26.2 points in the first run and −10.4 in the second. Both runs are in [`results/`](results/), and the [decision log](docs/DECISION_LOG.md) records the change.
</details>

## Poster

<a href="poster/poster_A0_landscape.pdf"><img src="poster/poster_web.webp" alt="A0 poster: Knowing where an AI agent failed is not always worth the cost of finding out" width="100%"></a>

Print the [A0 PDF](poster/poster_A0_landscape.pdf), share the [LinkedIn version](poster/poster_linkedin.png), or [edit the source](poster/).

## Method

![Method. One: take a failed run whose fault is known. Two: try again from every step, with no note, a general warning or a pointer. Three: compare policies on the same attempts at the same price.](assets/method.png)

The fault is planted, so the true faulty step is known. Recording attempts from every step makes it possible to replay any recovery policy, and any diagnosis accuracy, on the same data. The [protocol](docs/PROTOCOL.md) was fixed before the first full run.

## Architecture

![Architecture. Tasks and faults feed the agent and model, failed runs go to the recovery laboratory, and the recorded data goes to the analysis.](assets/architecture.png)

## Reproduce

### 1. Check the published numbers: no GPU, under a minute

```bash
git clone https://github.com/satkynovilgiz/beyond-confidence
cd beyond-confidence
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python scripts/reproduce.py --figures
```

This confirms that the recorded files are unchanged, repeats the analysis, and compares every number with the published ones. Expected output:

```text
pass  the recorded files are unchanged
pass  every number equals the published one

Primary comparison, points:       -10.4 [-18.5, -2.3]
Model names the faulty step:      3.6% (chance 13.7%)
Break-even accuracy:              57%
```

`pytest` runs all 103 tests, which also check this page against the data.

### 2. Repeat the experiment: free GPU, several hours

| Where | How |
| --- | --- |
| **Kaggle**, used for the paper | Import [the notebook](notebooks/beyond_confidence_kaggle.ipynb), choose **GPU T4 x2** and **Internet on**, then **Save & Run All** |
| **Your own GPU machine** | `pip install vllm -e .` then `python scripts/run_pilot.py --model qwen3-14b --full` |

The [run guide](docs/PILOT_GUIDE.md) has the details. New attempts are sampled, so expect results close to ours, not identical.

### 3. Rebuild the figures and the paper

```bash
python assets/src/build_visuals.py    # diagrams on this page; needs Chrome and the Inter font
python figures/make_figures.py        # decision-model figures
paper/build.sh                        # paper and supplement; needs LaTeX
```

## Repository

```text
paper/        paper and supplement: PDF and LaTeX
results/      both full runs: data, metrics and reports
src/          recoverlab, the experiment software
scripts/      reproduce.py, run_pilot.py
notebooks/    Kaggle notebook of the reported run
poster/       A0 and LinkedIn posters, with their source
figures/      charts and their code
assets/       diagrams on this page and their code
docs/         protocol, decision log, novelty analysis, run guide
tests/        103 tests
```

## Limitations

- One model (Qwen3-14B, 4-bit) and short synthetic tasks. A stronger model or a separate diagnosis tool may do much better.
- Faults are injected, one per run. Natural failures are messier.
- An exact checker tells the agent that it failed. Real agents rarely have one.
- The break-even accuracy is known only roughly: 33% to 89%.

## Citation

```bibtex
@misc{satkynov2026beyondconfidence,
  title  = {Beyond Confidence: Adaptive Verification and Error Recovery in Autonomous {LLM} Agents},
  author = {Satkynov, Ilgiz},
  year   = {2026},
  note   = {Preprint. Cohere Labs Community},
  url    = {https://github.com/satkynovilgiz/beyond-confidence}
}
```

## Author and acknowledgements

**Ilgiz Satkynov**, Cohere Labs Community. The affiliation describes community membership. It does not imply endorsement, employment, funding or review by Cohere or Cohere Labs.

**AI assistance.** Claude, by Anthropic, assisted with the literature search, decision model, protocol, code, running and analysing the experiment, figures and drafting. The author set the direction and is responsible for the work. The [decision log](docs/DECISION_LOG.md) says who decided what.

Code is released under [Apache-2.0](LICENSE).
