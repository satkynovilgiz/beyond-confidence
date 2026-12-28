"""Poster versions of the charts, with larger type."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "figures"))
import matplotlib; matplotlib.use("Agg")
import segno
import diagrams, theory_figures as t
from style import save
OUT = Path(__file__).resolve().parent / "assets"; OUT.mkdir(exist_ok=True)
save(diagrams.overview(), OUT / "overview", ("svg",))
save(t.break_even(size=(3.0, 2.15)), OUT / "break_even", ("svg",))
save(t.patterns(size=(5.9, 2.3)), OUT / "patterns", ("svg",))
segno.make("https://github.com/satkynovilgiz/beyond-confidence", error="m").save(str(OUT / "qr.svg"), dark="#12305B", border=0, scale=10)
