"""The three-part result figure of the README, in the poster's style: one ink, greys and one accent.
Usage: python figures/readme_results.py RUN_FOLDER [OUTPUT.png]"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INK, ACCENT, GREY, MID, PALE, WASH = "#17191C", "#0F6B54", "#62676E", "#9BA0A6", "#D3D6D9", "#F0F1F2"
ROOT = Path(__file__).resolve().parents[1]
M = json.loads((Path(sys.argv[1]) / "metrics.json").read_text())
plt.rcParams.update({"font.family": ["Inter", "DejaVu Sans"], "font.size": 9, "text.color": INK, "axes.labelcolor": GREY, "axes.titlesize": 11, "axes.titlelocation": "left",
                     "axes.titlecolor": INK, "axes.titlepad": 12, "xtick.color": GREY, "ytick.color": GREY, "axes.edgecolor": MID, "axes.linewidth": .7,
                     "ytick.major.size": 0, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False})
fig, (a, b) = plt.subplots(1, 2, figsize=(9, 3.5), gridspec_kw={"width_ratios": [1.35, 1]})
fig.subplots_adjust(left=.045, right=.99, top=.87, bottom=.17, wspace=.14)

d = M["dose_response"]
x, u = 100 * np.array([r["accuracy"] for r in d]), 100 * np.array([r["utility_minus_restart"] for r in d])
even, (lo, hi) = 100 * M["break_even"]["all"]["estimate"], (100 * v for v in M["break_even"]["all"]["interval"])
own, acc = 100 * M["policies"]["diagnose_top1"]["utility_minus_restart"][0], 100 * M["locator"]["top1"][0]
a.fill_between(x, u[:, 1], u[:, 2], color=WASH, lw=0)
a.axhline(0, color=INK, lw=.8)
a.plot(x, u[:, 0], color=INK, lw=1.8)
a.plot([lo, hi], [0, 0], color=ACCENT, lw=3.2, solid_capstyle="butt", zorder=4)
a.plot([even], [0], "o", color=ACCENT, ms=11, mec="white", mew=1.5, zorder=5)
a.plot([acc], [own], "o", color=INK, ms=9, mec="white", mew=1.5, zorder=5)
a.text(even - 2, 12, f"{even:.0f}% breaks even", ha="right", color=ACCENT, fontsize=12)
a.text(even - 2, 6, f"95% interval {lo:.0f}% to {hi:.0f}%", ha="right", color=GREY)
a.text(acc + 4, own - 9, f"This model, {acc:.1f}% right", fontsize=10.5)
a.text(acc + 4, own - 15, f"{own:.1f} points".replace("-", "−"), color=GREY)
a.text(102.5, -2, "same as a restart", ha="right", va="top", color=GREY)
a.set(xlim=(-1.5, 103), ylim=(-42, 33), xticks=x, yticks=[-40, -20, 0, 20], xlabel="How often the diagnosis names the right step",
      title="Gain over a restart, in points")
a.set_xticklabels([f"{v:.0f}%" for v in x])
a.set_yticklabels(["−40", "−20", "0", "+20"])

notes = (("plain", PALE, "No note"), ("generic", MID, "Warning"), ("flagged", ACCENT, "Pointer to the step"))
for g, kind in enumerate(("transient", "persistent")):
    for i, (key, col, name) in enumerate(notes):
        v, lo, hi = (100 * q for q in M["depth"][f"{kind} | just before fault | {key}"][:3])
        b.bar(g * 3.6 + i, max(v, .7), width=.8, color=col, label=None if g else name)
        if hi > lo:
            b.plot([g * 3.6 + i] * 2, [lo, hi], color=INK, lw=1.1)
        b.text(g * 3.6 + i, max(hi, v) + 2.5, f"{v:.0f}%", ha="center", fontsize=11, color=ACCENT if key == "flagged" else INK)
b.set(xlim=(-.5, 6.1), ylim=(0, 128), xticks=[1, 4.6], yticks=[], title="Recovery success, by the help given")
b.set_xticklabels(["One-time fault", "Repeating fault"], color=INK)
b.tick_params(axis="x", length=0, pad=6)
b.legend(loc="upper left", ncols=3, frameon=False, labelcolor=GREY, handlelength=.8, handleheight=.8, handletextpad=.4, columnspacing=1.1, borderaxespad=0, bbox_to_anchor=(0, 1.02))
fig.savefig(sys.argv[2] if len(sys.argv) > 2 else ROOT / "figures" / "readme_results.png", dpi=300, facecolor="white")
