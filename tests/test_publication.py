"""The published pages must agree with the recorded data."""
import gzip
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "results" / "second_run"
M = json.loads((RUN / "metrics.json").read_text())


def signed(v):
    return f"{100 * v:+.1f}".replace("-", "−")


def headline():
    primary = next(v for k, v in M["hypotheses"].items() if k.startswith("primary"))
    even = M["break_even"]["all"]
    return {"diagnosis accuracy": f"{100 * M['locator']['top1'][0]:.1f}%", "chance": f"{100 * M['locator']['chance']:.1f}%",
            "primary": signed(primary[0]), "primary low": signed(primary[1]), "primary high": signed(primary[2]),
            "break-even": f"{100 * even['estimate']:.0f}%", "break-even range": f"{100 * even['interval'][0]:.0f} to {100 * even['interval'][1]:.0f}",
            "perfect diagnosis": signed(M["dose_response"][-1]["utility_minus_restart"][0])}


@pytest.mark.parametrize("name, value", headline().items())
def test_readme_numbers_match_the_data(name, value):
    assert value in (ROOT / "README.md").read_text(encoding="utf-8")


def test_recorded_files_are_unchanged():
    m = json.loads((RUN / "manifest.json").read_text())
    assert hashlib.sha256((RUN / "runs.jsonl").read_bytes()).hexdigest() == m["runs_sha256"]
    assert hashlib.sha256(gzip.decompress((RUN / "recoveries.jsonl.gz").read_bytes())).hexdigest() == m["recoveries_sha256"]


@pytest.mark.parametrize("page", [p for p in sorted(ROOT.rglob("*.md")) if not any(x == "runs" or x.startswith(".") for x in p.relative_to(ROOT).parts)], ids=lambda p: str(p.relative_to(ROOT)))
def test_local_links_work(page):
    for link in re.findall(r"(?:\]\(|href=\"|src=\")([^)\"#]+)", page.read_text(encoding="utf-8")):
        if not link.startswith(("http", "mailto")):
            assert (page.parent / link).exists(), link


def test_poster_charts_show_the_data():
    chart = {p.stem: p.read_text(encoding="utf-8") for p in (ROOT / "poster" / "src" / "charts").glob("*.svg")}
    P = M["policies"]
    for key in ("restart", "restart_with_warning", "value_gate", "diagnose_top1", "reconsider", "redo_last_step", "oracle_location"):
        assert f">{P[key]['tokens'] / 1000:.1f}k<" in chart["policies"], key
    for key, v in M["depth"].items():
        if "just before fault" in key:
            assert f">{100 * v[0]:.0f}%<" in chart["faults"], key
    for name in ("accuracy", "accuracy_social"):
        assert f"{100 * M['break_even']['all']['estimate']:.0f}% breaks even" in chart[name]
        assert signed(P["diagnose_top1"]["utility_minus_restart"][0]) in chart[name]


def test_poster_files_have_the_promised_size():
    box = re.search(rb"/MediaBox\s*\[\s*0 0 ([\d.]+) ([\d.]+)", (ROOT / "poster" / "poster_A0_landscape.pdf").read_bytes())
    assert [round(float(v) * 25.4 / 72) for v in box.groups()] == [1189, 841]
    for name, size in (("poster_A0_landscape.png", (14042, 9933)), ("poster_linkedin.png", (2160, 2700))):
        assert struct.unpack(">II", (ROOT / "poster" / name).read_bytes()[16:24]) == size, name


def test_analysis_reproduces_the_published_numbers(monkeypatch, tmp_path):
    sys.path.insert(0, str(ROOT / "scripts"))
    import reproduce
    monkeypatch.setattr(reproduce, "OUT", tmp_path / "again")
    monkeypatch.setattr(sys, "argv", ["reproduce.py"])
    assert reproduce.main() == 0
