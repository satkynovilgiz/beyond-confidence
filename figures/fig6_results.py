"""Figure 6: recovery by resume point and what the model blames. Usage: python figures/fig6_results.py RUN_FOLDER"""
import collections
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

run = Path(sys.argv[1])
depth = json.load(open(run / "metrics.json"))["depth"]
blame = collections.Counter()
for line in open(run / "recoveries.jsonl", encoding="utf-8"):
    r = json.loads(line)
    if r["fault_step"]:
        k = int(np.argmax(r["diagnosis"]["posterior"])) + 1
        blame["answer" if k > r["T"] else "right" if k == r["fault_step"] else "later" if k > r["fault_step"] else "earlier"] += 1

plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "axes.titlelocation": "left", "axes.labelsize": 9, "xtick.labelsize": 7, "ytick.labelsize": 7,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False})
fig, ax = plt.subplots(1, 3, figsize=(7.1, 2.75), gridspec_kw={"width_ratios": [1, 1, 1.05]})
fig.subplots_adjust(left=.075, right=.99, top=.86, bottom=.27, wspace=.28)
for a, kind, title in ((ax[0], "transient", "One-time fault"), (ax[1], "persistent", "Repeating fault")):
    for note, col, mk, dx, lab in (("plain", "#14305E", "o", -.12, "no note"), ("generic", "#D9782D", "s", .12, "general warning")):
        v = np.array([depth[f"{kind} | {p} | {note}"][:3] for p in ("fault removed", "just before fault", "fault kept")]) * 100
        a.errorbar(np.arange(3) + dx, v[:, 0], yerr=[np.clip(v[:, 0] - v[:, 1], 0, None), np.clip(v[:, 2] - v[:, 0], 0, None)],
                   fmt=mk, color=col, ms=5, lw=1.2, capsize=2.5, label=lab)
    a.set(xticks=range(3), xticklabels=["earlier", "just before\nthe fault", "after\nthe fault"], xlim=(-.5, 2.5), ylim=(-5, 105),
          yticks=[0, 25, 50, 75, 100], title=title, xlabel="Where the run resumes")
    a.grid(axis="y", color="#E6E6E6", lw=.6)
    a.set_axisbelow(True)
ax[0].set_ylabel("Recovery success (%)")
ax[1].legend(loc="upper right")
n = [blame[k] for k in ("right", "earlier", "later", "answer")]
ax[2].barh(range(4), n, color=["#1B8A7A", "#9AA5B4", "#9AA5B4", "#14305E"], height=.62)
for i, k in enumerate(n):
    ax[2].text(k + 1.2, i, str(k), va="center")
ax[2].set(yticks=range(4), yticklabels=["right\nstep", "earlier\nstep", "later\nstep", "only the\nanswer"], xlim=(0, max(n) * 1.18),
          xlabel=f"Diagnoses (of {sum(n)})", title="What the model blames")
ax[2].invert_yaxis()
for a, l, dx in zip(ax, "abc", (-.16, -.16, -.27)):
    a.text(dx, 1.02, l, transform=a.transAxes, fontsize=10, fontweight="bold")
out = Path(__file__).resolve().parents[1] / "paper" / "figures" / "fig6_results.png"
fig.savefig(out if len(sys.argv) < 3 else sys.argv[2], dpi=400, bbox_inches="tight")
