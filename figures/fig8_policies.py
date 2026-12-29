"""Every recovery policy against a plain restart, tokens included.
Usage: python figures/fig8_policies.py RUN_FOLDER [OUTPUT.png]"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NAVY, TEAL, ORANGE, GREY = "#14305E", "#1B8A7A", "#B85C14", "#6B6B6B"
ROWS = [("oracle_location", "Go to the true faulty step*", TEAL, "D"),
        ("restart_with_warning", "Restart with a general warning", NAVY, "o"),
        ("restart", "Restart", NAVY, "o"),
        ("value_gate", "Buy a diagnosis when it seems worth it", ORANGE, "s"),
        ("diagnose_top1", "Diagnose and trust the named step", ORANGE, "s"),
        ("reconsider", "Keep everything and reconsider", GREY, "^"),
        ("redo_last_step", "Redo the last step", GREY, "^")]

run = Path(sys.argv[1])
P = json.load(open(run / "metrics.json"))["policies"]
plt.rcParams.update({"font.size": 9, "axes.labelsize": 9, "xtick.labelsize": 8, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.spines.left": False})
fig, ax = plt.subplots(figsize=(7.2, 3.3))
fig.subplots_adjust(left=.37, right=.80, top=.89, bottom=.16)
ax.axvline(0, color=GREY, lw=.9, zorder=1)
for i, (key, name, col, mk) in enumerate(ROWS):
    v, lo, hi = (100 * x for x in P[key]["utility_minus_restart"])
    if key != "restart":
        ax.plot([lo, hi], [i, i], color=col, lw=1.8, solid_capstyle="round", zorder=2)
    ax.plot(v, i, mk, color=col, ms=6.5, zorder=3)
    for x, s in ((1.13, f"{100 * P[key]['success'][0]:.0f}%"), (1.36, f"{P[key]['tokens'] / 1000:.1f}k")):
        ax.text(x, i, s, transform=ax.get_yaxis_transform(), ha="right", va="center")
for x, s in ((1.13, "Success"), (1.36, "Tokens")):
    ax.text(x, -.85, s, transform=ax.get_yaxis_transform(), ha="right", va="center", color=GREY, fontsize=8)
ax.set(yticks=range(len(ROWS)), yticklabels=[r[1] for r in ROWS], ylim=(len(ROWS) - .5, -.6), xlim=(-50, 37),
       xticks=range(-40, 31, 10), xlabel="Utility minus a restart (points, 95% interval)")
ax.tick_params(axis="y", length=0)
ax.grid(axis="x", color="#EDEDED", lw=.6)
ax.set_axisbelow(True)
root = Path(__file__).resolve().parents[1]
fig.savefig(sys.argv[2] if len(sys.argv) > 2 else root / "figures" / "fig8_policies.png", dpi=300, bbox_inches="tight", facecolor="white")
