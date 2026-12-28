"""Shared visual identity: colours, type and saving."""
import matplotlib as mpl
import matplotlib.pyplot as plt

NAVY, TEAL, GREEN, FAULT, GREY = "#12305B", "#0B7F86", "#3A9A5B", "#C2502E", "#5F6B7A"
PALE = {"navy": "#E8EDF5", "teal": "#E2F2F2", "green": "#E6F4EA", "fault": "#FBE9E3", "grey": "#F1F3F6"}


def use(base=8.0):
    mpl.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": ["Inter", "DejaVu Sans"], "font.size": base,
        "axes.titlesize": base + 1, "axes.labelsize": base, "xtick.labelsize": base - 1, "ytick.labelsize": base - 1,
        "legend.fontsize": base - 1, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": NAVY,
        "axes.labelcolor": NAVY, "text.color": NAVY, "xtick.color": NAVY, "ytick.color": NAVY, "axes.titlelocation": "left",
        "axes.titleweight": "regular", "legend.frameon": False, "axes.linewidth": 0.8, "pdf.fonttype": 42, "svg.fonttype": "path",
        "figure.facecolor": "white", "savefig.facecolor": "white", "mathtext.fontset": "dejavusans"})


def save(fig, stem, exts=("pdf", "png", "svg"), dpi=400):
    for e in exts:
        fig.savefig(f"{stem}.{e}", dpi=dpi, bbox_inches="tight", pad_inches=0.04)
