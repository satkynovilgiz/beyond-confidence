"""Every recovery policy against a plain restart, tokens included.
Usage: python figures/fig8_policies.py RUN_FOLDER [OUTPUT.png]"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, ACCENT, GREY, MID = "#17191C", "#0F6B54", "#62676E", "#9BA0A6"
ROWS = [("oracle_location", "Go to the true faulty step*"),
        ("restart_with_warning", "Restart with a general warning"),
        ("restart", "Restart"),
        ("value_gate", "Our policy: diagnose only if worth it"),
        ("diagnose_top1", "Diagnose and trust the named step"),
        ("reconsider", "Keep everything and reconsider"),
        ("redo_last_step", "Redo the last step")]

run = Path(sys.argv[1])
P = json.load(open(run / "metrics.json"))["policies"]
plt.rcParams.update({"font.family": ["Inter", "DejaVu Sans"], "text.color": INK, "axes.labelcolor": GREY, "xtick.color": GREY, "axes.edgecolor": MID, "axes.linewidth": .7,
                     "font.size": 9, "axes.labelsize": 9, "xtick.labelsize": 8, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.spines.left": False})
fig, ax = plt.subplots(figsize=(7.2, 3.3))
fig.subplots_adjust(left=.37, right=.80, top=.89, bottom=.16)
ax.axvline(0, color=INK, lw=.8, zorder=1)
for i, (key, name) in enumerate(ROWS):
    col, ref = ACCENT if key == "value_gate" else INK, key == "oracle_location"
    v, lo, hi = (100 * x for x in P[key]["utility_minus_restart"])
    if key != "restart":
        ax.plot([lo, hi], [i, i], color=col, lw=1.4, solid_capstyle="round", zorder=2)
    ax.plot(v, i, "o", color=col, mfc="white" if ref else col, mec=col if ref else "white", mew=1.4, ms=8.5, zorder=3)
    for x, s in ((1.13, f"{100 * P[key]['success'][0]:.0f}%"), (1.36, f"{P[key]['tokens'] / 1000:.1f}k")):
        ax.text(x, i, s, transform=ax.get_yaxis_transform(), ha="right", va="center", color=GREY)
for x, s in ((1.13, "Success"), (1.36, "Tokens")):
    ax.text(x, -.85, s, transform=ax.get_yaxis_transform(), ha="right", va="center", color=GREY, fontsize=8)
ax.set(yticks=range(len(ROWS)), yticklabels=[r[1] for r in ROWS], ylim=(len(ROWS) - .5, -.6), xlim=(-50, 37),
       xticks=range(-40, 31, 10), xlabel="Utility minus a restart (points, 95% interval)")
ax.tick_params(axis="y", length=0)
for label, (key, _) in zip(ax.get_yticklabels(), ROWS):
    label.set_color(ACCENT if key == "value_gate" else INK)
root = Path(__file__).resolve().parents[1]
fig.savefig(sys.argv[2] if len(sys.argv) > 2 else root / "figures" / "fig8_policies.png", dpi=300, bbox_inches="tight", facecolor="white")
