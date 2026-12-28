"""Schematics: research overview, experiment pipeline and candidate policy."""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon

from style import FAULT, GREEN, GREY, NAVY, PALE, TEAL, use


def box(ax, x, y, w, h, title, body="", fc=PALE["grey"], ec=NAVY, fs=8, tc=None, lw=1.0, dy=0.0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.09", fc=fc, ec=ec, lw=lw))
    if body:
        ax.text(x + w / 2, y + h * 0.70 + dy, title, ha="center", va="center", fontsize=fs, fontweight="bold", color=tc or ec)
        ax.text(x + w / 2, y + h * 0.34 + dy, body, ha="center", va="center", fontsize=fs - 1, color=NAVY, linespacing=1.3)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=fs, fontweight="bold", color=tc or ec, linespacing=1.25)


def arrow(ax, a, b, color=NAVY, rad=0.0, lw=1.2, ls="-"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=9, lw=lw, color=color, ls=ls,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=1, shrinkB=1))


def canvas(w, h, W, H):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set(xlim=(0, W), ylim=(0, H)); ax.set_aspect("equal"); ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    return fig, ax


def overview(k=1.0):
    use(8 * k)
    fs = 8 * k
    fig, ax = canvas(7.2 * k, 3.95 * k, 12.7, 6.97)
    ax.text(0.1, 6.75, "An agent fails after six steps. One of them was the cause.", fontsize=fs + 1 * k, va="center")
    xs = [0.1 + i * 1.62 for i in range(6)]
    for i, x in enumerate(xs):
        bad, after = i == 2, i > 2
        fc, ec = (PALE["fault"], FAULT) if bad else (("white", GREY) if after else (PALE["teal"], TEAL))
        box(ax, x, 5.05, 1.26, 1.1, f"Step {i+1}", fc=fc, ec=ec, fs=fs)
        if i:
            arrow(ax, (x - 0.36, 5.6), (x, 5.6), GREY)
    box(ax, 10.15, 5.05, 1.9, 1.1, "Wrong answer", fc="white", ec=FAULT, fs=fs)
    arrow(ax, (9.46, 5.6), (10.15, 5.6), GREY)
    ax.text(xs[2] + 0.63, 4.8, "silent fault", ha="center", va="top", color=FAULT, fontsize=fs - 1 * k)
    ax.text(xs[4] + 0.63, 4.8, "built on a wrong result", ha="center", va="top", color=GREY, fontsize=fs - 1 * k)
    rows = [("Restart", "Redo all six steps", 0, None, NAVY, "No diagnosis cost.\nRepeats good work."),
            ("Diagnose correctly", "Keep steps 1–2", 2, "ok", TEAL, "Pays for a diagnosis.\nSaves work and gives guidance."),
            ("Diagnose wrongly", "Keep the fault", 4, "bad", FAULT, "Pays for a diagnosis.\nLikely to fail again.")]
    for j, (t, s, keep, st, col, note) in enumerate(rows):
        y = 3.0 - j * 1.32
        ax.text(0.1, y + 0.62, t, fontweight="bold", color=col, va="center", fontsize=fs)
        ax.text(0.1, y + 0.18, s, color=NAVY, va="center", fontsize=fs - 1 * k)
        for i in range(6):
            kept = i < keep
            isbad = kept and i == 2
            fc = PALE["fault"] if isbad else (PALE["teal"] if kept else col)
            ax.add_patch(FancyBboxPatch((3.75 + i * 0.94, y + 0.08), 0.8, 0.62, boxstyle="round,pad=0,rounding_size=0.08",
                                        fc=fc, ec=FAULT if isbad else (TEAL if kept else col), lw=1))
            ax.text(4.15 + i * 0.94, y + 0.39, str(i + 1), ha="center", va="center", fontsize=fs - 1 * k,
                    color="white" if not kept else NAVY, fontweight="bold")
        ax.text(9.75, y + 0.39, note, va="center", fontsize=fs - 1 * k, linespacing=1.35)
    ax.text(3.75, 4.02, "Pale: kept from the failed run.  Solid: done again.", fontsize=fs - 1 * k, color=GREY, va="center")
    return fig


def pipeline(k=1.0):
    use(8 * k)
    fs = 8 * k
    fig, ax = canvas(7.2 * k, 3.0 * k, 14.4, 6.0)
    top = [("1  Attempt", "36 tasks, 5 conditions\nmaths, science, planning", PALE["navy"], NAVY),
           ("2  Fail", "Exact checker marks\nfailed runs", PALE["fault"], FAULT),
           ("3  Diagnose", "Model gives a probability\nfor every step", PALE["teal"], TEAL),
           ("4  Branch", "Resume after every step,\nwith and without a pointer", PALE["green"], GREEN)]
    for i, (t, b, fc, ec) in enumerate(top):
        box(ax, 0.1 + i * 3.62, 3.75, 3.2, 1.75, t, b, fc, ec, fs)
        if i:
            arrow(ax, (0.1 + i * 3.62 - 0.42, 4.62), (0.1 + i * 3.62, 4.62))
    ax.add_patch(FancyBboxPatch((0.1, 0.25), 14.06, 2.55, boxstyle="round,pad=0,rounding_size=0.09", fc="white", ec=NAVY, lw=1))
    arrow(ax, (12.56, 3.75), (12.56, 2.8))
    ax.text(0.45, 2.38, "5  Replay every policy on the same recorded branches, with all tokens charged", fontweight="bold", va="center", fontsize=fs)
    cols = [("No diagnosis", "Stop, restart, warn and restart,\nreconsider, redo last step", GREY),
            ("Always diagnose", "Trust the named step, 80% coverage,\nlearned value", TEAL),
            ("Diagnose when worth it", "Candidate policy", GREEN),
            ("Reference only", "True step,\nbest action", NAVY)]
    for x, (t, b, c) in zip((0.45, 4.45, 8.75, 12.05), cols):
        ax.text(x, 1.72, t, fontweight="bold", color=c, va="center", fontsize=fs)
        ax.text(x, 1.36, b, va="top", fontsize=fs - 1 * k, linespacing=1.35)
    return fig


def policy(k=1.0):
    use(8 * k)
    fs = 8 * k
    fig, ax = canvas(7.2 * k, 2.75 * k, 14.4, 5.5)
    box(ax, 0.1, 2.05, 2.35, 1.4, "Failed run", "steps, errors, cost", PALE["fault"], FAULT, fs)
    cx, cy, dx, dy = 5.05, 2.75, 1.85, 1.35
    ax.add_patch(Polygon([(cx - dx, cy), (cx, cy + dy), (cx + dx, cy), (cx, cy - dy)], fc=PALE["navy"], ec=NAVY, lw=1))
    ax.text(cx, cy, "Is a diagnosis\nworth its price?", ha="center", va="center", fontweight="bold", fontsize=fs, linespacing=1.3)
    arrow(ax, (2.45, 2.75), (3.2, 2.75))
    box(ax, 7.5, 3.75, 2.75, 1.5, "Diagnose", "probability per step", PALE["teal"], TEAL, fs)
    box(ax, 11.1, 3.75, 3.1, 1.5, "Go back by value", "best resume point,\npointer to next step", PALE["green"], GREEN, fs)
    box(ax, 7.5, 0.25, 6.7, 1.5, "Recover without a diagnosis", "restart, restart with a warning, reconsider or redo last step", PALE["grey"], GREY, fs)
    arrow(ax, (cx, cy + dy), (7.5, 4.5), TEAL, -0.2)
    arrow(ax, (cx, cy - dy), (7.5, 1.0), GREY, 0.2)
    arrow(ax, (10.25, 4.5), (11.1, 4.5), TEAL)
    ax.text(5.55, 4.72, "yes", color=TEAL, fontweight="bold", ha="center", fontsize=fs)
    ax.text(5.55, 0.78, "no", color=GREY, fontweight="bold", ha="center", fontsize=fs)
    ax.text(10.85, 2.75, "Trained on recovery outcomes, never on fault labels", ha="center", va="center", fontsize=fs - 1 * k, color=NAVY)
    return fig
