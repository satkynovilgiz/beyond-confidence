"""Charts of the decision model. These are calculations, not measurements of agents."""
import csv
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from recoverlab import theory as t  # noqa: E402
from style import FAULT, GREEN, GREY, NAVY, TEAL, use  # noqa: E402


def break_even(k=1.0, size=(3.45, 2.75)):
    use(8 * k)
    fig, ax = plt.subplots(figsize=(size[0] * k, size[1] * k), layout="constrained")
    g = np.linspace(0, 0.4, 161)
    for T, c, lam, col, ls, lab in ((6, .5, .02, NAVY, "-", "6 short steps"), (10, 1, .02, TEAL, "--", "10 medium steps"),
                                    (20, 3, .005, GREEN, "-.", "20 long steps")):
        a = [t.break_even_accuracy(T, c, 1.5 * c, lam, .5 + x, .5, .05) for x in g]
        ax.plot(100 * g, 100 * np.array(a), color=col, ls=ls, lw=1.8 * k, label=lab)
    ax.set(xlabel="Success gained from correct guidance (points)", ylabel="Accuracy needed to match a restart (%)",
           xlim=(0, 40), ylim=(0, 100))
    ax.set_yticks(range(0, 101, 20))
    ax.legend(loc="upper right", handlelength=2.6)
    return fig


def patterns(k=1.0, size=(7.2, 2.7)):
    use(8 * k)
    rows = list(csv.DictReader(open(ROOT / "results/theory/policies.csv")))
    fig, axs = plt.subplots(1, 3, figsize=(size[0] * k, size[1] * k), sharey=True, layout="constrained")
    names = {"even": "Wrong guesses spread evenly", "near": "Wrong guesses near the fault", "late": "Wrong guesses after the fault"}
    lines = (("trust_named_step", "Trust the named step", FAULT, "--", 1.5), ("coverage_80", "Go back to 80% coverage", GREY, ":", 1.8),
             ("cost_aware", "Go back by expected value", TEAL, "-", 2.0))
    for ax, (p, title) in zip(axs, names.items()):
        z = [r for r in rows if r["error_pattern"] == p]
        x = [100 * float(r["accuracy"]) for r in z]
        ax.axhline(0, color=NAVY, lw=0.8 * k)
        for key, lab, col, ls, lw in lines:
            ax.plot(x, [float(r[key]) for r in z], color=col, ls=ls, lw=lw * k, label=lab)
        ax.set_title(title, fontsize=8 * k)
        ax.set(xlim=(0, 100), ylim=(-44, 30)); ax.set_xticks(range(0, 101, 25))
    axs[0].set_ylabel("Utility minus restart (points)")
    axs[1].set_xlabel("Chance that the right step is named (%)")
    fig.legend(*axs[0].get_legend_handles_labels(), loc="outside lower center", ncols=3, handlelength=3)
    return fig
