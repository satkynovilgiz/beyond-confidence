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


@pytest.mark.parametrize("page", [p for p in ROOT.rglob("*.md") if not {"runs", ".venv", "node_modules"} & set(p.relative_to(ROOT).parts)], ids=lambda p: str(p.relative_to(ROOT)))
def test_local_links_work(page):
    for link in re.findall(r"(?:\]\(|href=\"|src=\")([^)\"#]+)", page.read_text(encoding="utf-8")):
        if not link.startswith(("http", "mailto")):
            assert (page.parent / link).exists(), link
