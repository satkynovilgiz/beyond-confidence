"""Draw every diagram and decision-model chart as PDF, SVG and 400-dpi PNG."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import diagrams as d
import theory_figures as t
from style import save

HERE = Path(__file__).resolve().parent
for name, fn in (("fig1_overview", d.overview), ("fig2_pipeline", d.pipeline), ("fig3_policy", d.policy),
                 ("fig4_break_even", t.break_even), ("fig5_error_patterns", t.patterns)):
    fig = fn()
    save(fig, HERE / name)
    plt.close(fig)
    print(name)
