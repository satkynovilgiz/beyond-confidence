"""Charts of a finished experiment, drawn from its metrics.json.

    python figures/result_figures.py runs/pilot-qwen3-4b results/figures

Mock and partial runs are refused unless --test is given, and are then stamped.
"""
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from style import FAULT, GREEN, GREY, NAVY, TEAL, save, use

SHORT = {"stop": "Stop", "restart": "Restart", "restart_with_warning": "Restart with warning", "reconsider": "Reconsider",
         "redo_last_step": "Redo last step", "diagnose_top1": "Diagnose, named step", "diagnose_coverage80": "Diagnose, 80% coverage",
         "value_no_diagnosis": "Value, no diagnosis", "value_always_diagnose": "Value, always diagnose",
         "value_gate": "Value, diagnose if worth it", "oracle_location": "True step (reference)", "best_action_split": "Best action (reference)"}


def colour(n):
    return GREEN if n == "value_gate" else TEAL if "diagnose" in n or "coverage" in n else NAVY if n in ("oracle_location", "best_action_split") else GREY


def marker(n):
    return "D" if n == "value_gate" else "s" if "diagnose" in n or "coverage" in n else "^" if n in ("oracle_location", "best_action_split") else "o"


def err(ax, x, y, col, k=1.0, horizontal=False, **kw):
    lo, hi = [y[0] - y[1]], [y[2] - y[0]]
    args = dict(fmt=kw.pop("fmt", "o"), color=col, ms=5 * k, capsize=2.5 * k, lw=1.3 * k, **kw)
    ax.errorbar([y[0]], [x], xerr=[lo, hi], **args) if horizontal else ax.errorbar([x], [y[0]], yerr=[lo, hi], **args)


def dose(M, k=1.0):
    use(8 * k)
    fig, ax = plt.subplots(figsize=(3.45 * k, 2.6 * k), layout="constrained")
    D = M["dose_response"]
    x = [100 * d["accuracy"] for d in D]
    Y = 100 * np.array([d["utility_minus_restart"] for d in D])
    ax.axhline(0, color=NAVY, lw=0.8 * k)
    ax.fill_between(x, Y[:, 1], Y[:, 2], color=TEAL, alpha=0.18, lw=0, label="95% interval")
    ax.plot(x, Y[:, 0], color=TEAL, marker="o", ms=4 * k, lw=1.8 * k, label="Mean")
    ax.set(xlabel="Accuracy of the diagnosis (%)", ylabel="Utility minus restart (points)")
    ax.set_xticks(range(0, 101, 25)); ax.margins(y=0.08); ax.legend(loc="best")
    return fig


def forest(M, k=1.0, key="policies"):
    use(8 * k)
    P = {n: v for n, v in M[key].items() if n in SHORT and n != "restart"}
    order = [n for n in SHORT if n in P][::-1]
    fig, ax = plt.subplots(figsize=(4.6 * k, 3.1 * k), layout="constrained")
    ax.axvline(0, color=NAVY, lw=0.8 * k)
    for i, n in enumerate(order):
        err(ax, i, [100 * v for v in P[n]["utility_minus_restart"]], colour(n), k, True, fmt=marker(n))
    ax.set_yticks(range(len(order)), [SHORT[n] for n in order])
    ax.set(xlabel="Utility minus restart (points), 95% interval"); ax.margins(y=0.04)
    ax.grid(axis="x", color="#DDE2E9", lw=0.6 * k); ax.set_axisbelow(True)
    return fig


def cost_success(M, k=1.0):
    use(8 * k)
    fig, ax = plt.subplots(figsize=(4.6 * k, 3.1 * k), layout="constrained")
    P = [n for n in SHORT if n in M["policies"] and n != "stop"]
    for i, n in enumerate(P):
        v = M["policies"][n]
        ax.plot(v["tokens"] / 1000, 100 * v["success"][0], marker(n), color=colour(n), ms=6 * k)
        ax.annotate(str(i + 1), (v["tokens"] / 1000, 100 * v["success"][0]), xytext=(4 * k, 4 * k), textcoords="offset points", fontsize=7 * k)
    ax.set(xlabel="Tokens per recovery (thousands)", ylabel="Recovered (%)"); ax.margins(0.12)
    fig.legend([plt.Line2D([], [], ls="", marker=marker(n), color=colour(n), ms=4 * k) for n in P],
               [f"{i+1}  {SHORT[n]}" for i, n in enumerate(P)], loc="outside right upper", handletextpad=0.2)
    return fig


def depth(M, k=1.0):
    use(8 * k)
    fig, axs = plt.subplots(1, 2, figsize=(7.2 * k, 2.5 * k), sharey=True, layout="constrained")
    pos = ["fault removed", "just before fault", "fault kept"]
    for ax, kind in zip(axs, ("transient", "persistent")):
        for j, (note, col, m, lab) in enumerate((("plain", GREY, "o", "No note"), ("generic", NAVY, "^", "General warning"), ("flagged", TEAL, "s", "Pointer to the next step"))):
            for i, p in enumerate(pos):
                v = M["depth"].get(f"{kind} | {p} | {note}")
                if v:
                    err(ax, i + (j - 1) * .2, [100 * a for a in v[:3]], col, k, fmt=m, label=lab if i == 0 else None)
        ax.set_title(f"{kind.capitalize()} faults", fontsize=8 * k)
        ax.set_xticks(range(3), ["Resume earlier", "Just before\nthe fault", "After the fault"]); ax.set(xlim=(-.5, 2.5), ylim=(-4, 104))
    axs[0].set_ylabel("Recovered (%), 95% interval")
    fig.legend(*axs[0].get_legend_handles_labels(), loc="outside lower center", ncols=3)
    return fig


def token_value(M, k=1.0):
    use(8 * k)
    fig, ax = plt.subplots(figsize=(4.6 * k, 2.8 * k), layout="constrained")
    ls = sorted(M["by_lambda"], key=float)
    ax.axhline(0, color=NAVY, lw=0.8 * k)
    for n, col, st in (("restart_with_warning", NAVY, "--"), ("diagnose_top1", GREY, ":"), ("value_no_diagnosis", FAULT, "-."),
                       ("value_always_diagnose", TEAL, "-"), ("value_gate", GREEN, "-")):
        y = [100 * M["by_lambda"][l][n][0] for l in ls if n in M["by_lambda"][l]]
        if len(y) == len(ls):
            ax.plot(range(len(ls)), y, color=col, ls=st, marker=marker(n), ms=4 * k, lw=1.6 * k, label=SHORT[n])
    ax.set_xticks(range(len(ls)), ls)
    ax.set(xlabel="Value of 1,000 tokens, as a share of a solved task", ylabel="Utility minus restart (points)"); ax.margins(0.05)
    fig.legend(loc="outside lower center", ncols=2, handlelength=3)
    return fig


FIGS = {"fig_dose_response": dose, "fig_policies": forest, "fig_cost_success": cost_success, "fig_resume_point": depth, "fig_token_value": token_value}


def main():
    a = argparse.ArgumentParser(); a.add_argument("run"); a.add_argument("out"); a.add_argument("--test", action="store_true")
    x = a.parse_args()
    M = json.loads((Path(x.run) / "metrics.json").read_text())
    if not M["run"]["reportable"] and not x.test:
        raise SystemExit("This run is a mock or a partial test. It must not be turned into result figures.")
    if "policies" not in M:
        raise SystemExit("Too few failures were studied to draw results.")
    out = Path(x.out); out.mkdir(parents=True, exist_ok=True)
    for name, f in FIGS.items():
        fig = f(M)
        if not M["run"]["reportable"]:
            fig.text(.5, .5, "NOT A RESULT", ha="center", va="center", fontsize=26, color=FAULT, alpha=.35, rotation=20)
        save(fig, out / name); plt.close(fig)


if __name__ == "__main__":
    main()
