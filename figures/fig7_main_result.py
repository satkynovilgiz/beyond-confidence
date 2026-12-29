"""Main result: value of a diagnosis by accuracy, success by note, and what the model blames.
Usage: python figures/fig7_main_result.py RUN_FOLDER [OUTPUT.png]"""
import collections
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

run = Path(sys.argv[1])
M = json.load(open(run / "metrics.json"))
rec = [json.loads(x) for x in open(run / "recoveries.jsonl", encoding="utf-8")]
blame, right = collections.Counter(), []
for r in rec:
    if r["fault_step"]:
        k = int(np.argmax(r["diagnosis"]["posterior"])) + 1
        right.append(k == r["fault_step"])
        blame["answer" if k > r["T"] else "right" if k == r["fault_step"] else "later" if k > r["fault_step"] else "earlier"] += 1
own = M["policies"]["diagnose_top1"]["utility_minus_restart"][0] * 100

plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "axes.titlelocation": "left", "axes.labelsize": 9, "xtick.labelsize": 7, "ytick.labelsize": 7,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False})
fig, (a, b, c) = plt.subplots(1, 3, figsize=(7.1, 2.85), gridspec_kw={"width_ratios": [1.25, 1, .8]})
fig.subplots_adjust(left=.075, right=.99, top=.87, bottom=.2, wspace=.42)
x = np.array([d["accuracy"] for d in M["dose_response"]]) * 100
u = np.array([d["utility_minus_restart"] for d in M["dose_response"]]) * 100
a.axhline(0, color="#6B6B6B", lw=.9)
a.fill_between(x, u[:, 1], u[:, 2], color="#1B8A7A", alpha=.18, lw=0)
a.plot(x, u[:, 0], "-o", color="#1B8A7A", ms=4, lw=1.6)
acc, line = 100 * np.mean(right), dict(arrowstyle="-", color="#6B6B6B", lw=.7)
a.plot([acc], [own], "D", color="#D9782D", ms=6)
a.annotate(f"the model's own\ndiagnosis: {acc:.1f}%", (acc, own), xytext=(17, -37), va="center", arrowprops=line)
even = float(np.interp(0, u[:, 0], x))
a.plot([even], [0], "o", mfc="white", mec="#14305E", ms=6.5, mew=1.4)
a.annotate(f"break-even: {even:.0f}%", (even, 0), xytext=(34, 22), ha="center", arrowprops=line)
a.text(102, -1.5, "restart", ha="right", va="top", color="#555555")
a.set(xlim=(-4, 104), ylim=(-44, 36), xticks=x, yticks=[-40, -20, 0, 20], xlabel="Diagnoses that are right (%)",
      ylabel="Utility minus a restart (points)", title="Accuracy decides")
for i, (note, name, col, mk) in enumerate((("plain", "no note", "#14305E", "o"), ("generic", "general warning", "#D9782D", "s"), ("flagged", "pointer", "#1B8A7A", "^"))):
    v = np.array([M["depth"][f"{k} | just before fault | {note}"][:3] for k in ("transient", "persistent")]) * 100
    b.errorbar(np.arange(2) + (i - 1) * .22, v[:, 0], yerr=[np.clip(v[:, 0] - v[:, 1], 0, None), np.clip(v[:, 2] - v[:, 0], 0, None)],
               fmt=mk, color=col, ms=5, lw=1.2, capsize=2.5, label=name)
b.set(xlim=(-.55, 1.5), ylim=(-5, 142), xticks=[0, 1], xticklabels=["one-time\nfault", "repeating\nfault"], yticks=[0, 25, 50, 75, 100],
      ylabel="Recovery success (%)", title="The fault decides")
b.grid(axis="y", color="#E6E6E6", lw=.6)
b.set_axisbelow(True)
b.legend(loc="upper right", bbox_to_anchor=(1.03, 1.03), handletextpad=.3, labelspacing=.25)
n = [blame[k] for k in ("right", "earlier", "later", "answer")]
c.barh(range(4), n, color=["#1B8A7A", "#9AA5B4", "#9AA5B4", "#14305E"], height=.62)
for i, k in enumerate(n):
    c.text(k + 1.5, i, str(k), va="center")
c.set(yticks=range(4), yticklabels=["right\nstep", "earlier\nstep", "later\nstep", "only the\nanswer"], xlim=(0, max(n) * 1.25),
      xlabel=f"Diagnoses (of {sum(n)})", title="What it blames")
c.invert_yaxis()
for ax, letter, dx in ((a, "a", -.15), (b, "b", -.2), (c, "c", -.42)):
    ax.text(dx, 1.02, letter, transform=ax.transAxes, fontsize=10, fontweight="bold")
root = Path(__file__).resolve().parents[1]
fig.savefig(sys.argv[2] if len(sys.argv) > 2 else root / "paper" / "figures" / "fig7_main_result.png", dpi=400, bbox_inches="tight")
print(f"own accuracy {acc:.1f}%, own utility {own:.1f}, break-even {even:.1f}%")
