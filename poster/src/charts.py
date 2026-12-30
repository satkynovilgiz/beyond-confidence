"""The poster charts as vector files, drawn from results/second_run/metrics.json.
One ink, greys, and one accent that marks what to look at.
Usage: python poster/src/charts.py [OUTPUT_FOLDER]"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "charts"
M = json.load(open(ROOT / "results" / "second_run" / "metrics.json"))
INK, ACCENT, GREY, MID, PALE, WASH = "#17191C", "#0F6B54", "#62676E", "#9BA0A6", "#D3D6D9", "#F0F1F2"
S = 26                                                   # smallest type on the A0 sheet, in points
plt.rcParams.update({"font.family": ["Inter"], "font.size": S, "svg.fonttype": "none", "text.color": INK, "axes.labelcolor": GREY,
                     "xtick.color": GREY, "ytick.color": GREY, "axes.edgecolor": MID, "axes.linewidth": 1.4, "xtick.major.width": 1.4, "xtick.major.size": 8,
                     "ytick.major.size": 0, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False})


def sheet(w, h, **k):
    fig, ax = plt.subplots(figsize=(w / 25.4, h / 25.4))
    fig.subplots_adjust(**k)
    fig.patch.set_alpha(0)
    ax.patch.set_alpha(0)
    return fig, ax


def accuracy(w=525, h=162, social=False):
    fig, a = sheet(w, h, **(dict(left=.085, right=.97, top=.99, bottom=.215) if social else dict(left=.052, right=.985, top=.99, bottom=.175)))
    d = M["dose_response"]
    x = 100 * np.array([r["accuracy"] for r in d])
    u = 100 * np.array([r["utility_minus_restart"] for r in d])
    even, (lo, hi) = 100 * M["break_even"]["all"]["estimate"], (100 * v for v in M["break_even"]["all"]["interval"])
    own, acc = 100 * M["policies"]["diagnose_top1"]["utility_minus_restart"][0], 100 * M["locator"]["top1"][0]
    a.fill_between(x, u[:, 1], u[:, 2], color=WASH, lw=0)
    a.axhline(0, color=INK, lw=1.6)
    a.plot(x, u[:, 0], color=INK, lw=4, solid_capstyle="round")
    a.plot([lo, hi], [0, 0], color=ACCENT, lw=7, solid_capstyle="butt", zorder=4)
    a.plot([even], [0], "o", color=ACCENT, ms=30, mec="white", mew=4, zorder=6)
    a.plot([acc], [own], "o", color=INK, ms=24, mec="white", mew=4, zorder=6)
    a.text(even - 1.5, 13.2, f"{even:.0f}% breaks even", ha="right", va="bottom", fontsize=42, color=ACCENT, fontweight=500)
    a.text(even - 1.5, 6.5, f"95% interval {lo:.0f}% to {hi:.0f}%", ha="right", va="bottom", color=GREY)
    a.text(acc + 3.4, own - 6.2, f"This model, {acc:.1f}% right", fontsize=34, fontweight=500, va="center")
    a.text(acc + 3.4, own - 13, f"{own:.1f} points".replace("-", "−"), color=GREY, va="center")
    a.text(98.5, u[-1, 0] + 3.5, f"+{u[-1, 0]:.1f}", ha="right", va="bottom", fontsize=34, fontweight=500)
    a.text(102.6, -2, "same as a restart", ha="right", va="top", color=GREY)
    a.set(xlim=(-1.5, 103), ylim=(-42, 33), xticks=x, yticks=[-40, -20, 0, 20], xlabel="How often the diagnosis names the right step")
    a.set_xticklabels([f"{v:.0f}%" for v in x])
    a.set_yticklabels(["−40", "−20", "0", "+20"])
    return fig


def faults(w=243, h=134):
    fig, a = sheet(w, h, left=0, right=1, top=.97, bottom=.13)
    for g, kind in enumerate(("transient", "persistent")):
        for i, (key, col) in enumerate((("plain", PALE), ("generic", MID), ("flagged", ACCENT))):
            v, lo, hi = (100 * q for q in M["depth"][f"{kind} | just before fault | {key}"][:3])
            x = g * 3.6 + i
            a.bar(x, max(v, .7), width=.8, color=col, zorder=2)
            if hi > lo:
                a.plot([x, x], [lo, hi], color=INK, lw=2.6, solid_capstyle="butt", zorder=3)
            a.text(x, max(hi, v) + 2.5, f"{v:.0f}%", ha="center", va="bottom", fontsize=33, fontweight=500, color=ACCENT if key == "flagged" else INK)
    a.set(xlim=(-.42, 6.02), ylim=(0, 113), xticks=[1, 4.6], yticks=[])
    a.set_xticklabels(["One-time fault", "Repeating fault"], fontsize=S, color=INK)
    a.tick_params(axis="x", length=0, pad=12)
    return fig


def policies(w=243, h=146):
    fig, a = sheet(w, h, left=.4, right=.85, top=.915, bottom=.185)
    rows = (("oracle_location", "True faulty step*"), ("restart_with_warning", "Warned restart"), ("restart", "Restart"), ("value_gate", "Our adaptive policy"),
            ("diagnose_top1", "Trust the diagnosis"), ("reconsider", "Keep all, rethink"), ("redo_last_step", "Redo last step"))
    a.axvline(0, color=INK, lw=1.6, zorder=1)
    for i, (key, name) in enumerate(rows):
        P, ours = M["policies"][key], key == "value_gate"
        v, lo, hi = (100 * q for q in P["utility_minus_restart"])
        col = ACCENT if ours else INK
        if key != "restart":
            a.plot([lo, hi], [i, i], color=col, lw=3.4, solid_capstyle="round", zorder=2)
        a.plot(v, i, "o", color=col, mfc="white" if key == "oracle_location" else col, mec=col if key == "oracle_location" else "white", mew=3.4, ms=19, zorder=3)
        a.text(-.89, i, name, transform=a.get_yaxis_transform(), va="center", color=col, fontweight=500 if ours else 400)
        a.text(1.333, i, f"{P['tokens'] / 1000:.1f}k", transform=a.get_yaxis_transform(), va="center", ha="right", color=GREY)
    a.text(1.333, -.95, "Tokens", transform=a.get_yaxis_transform(), va="center", ha="right", color=GREY)
    a.set(ylim=(len(rows) - .5, -.6), xlim=(-49, 36), yticks=[], xticks=[-40, -20, 0, 20], xlabel="Gain over a restart (points)")
    a.set_xticklabels(["−40", "−20", "0", "+20"])
    return fig


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for f, kw, name in ((accuracy, {}, "accuracy"), (faults, {}, "faults"), (policies, {}, "policies"), (accuracy, dict(w=310, h=150, social=True), "accuracy_social")):
        fig = f(**kw)
        fig.savefig(OUT / f"{name}.svg", transparent=True)
        plt.close(fig)
