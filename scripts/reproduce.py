"""Recompute every published number of the paper from the recorded run. No GPU; takes under a minute.

    python scripts/reproduce.py              # check the files, redo the analysis, compare with metrics.json
    python scripts/reproduce.py --figures    # the same, then redraw the result figures (needs matplotlib)
"""
import argparse
import gzip
import hashlib
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from recoverlab.analyze import analyze  # noqa: E402

SOURCE, OUT = ROOT / "results" / "second_run", ROOT / "runs" / "reproduced"


def differences(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            yield from differences(a.get(k), b.get(k), f"{path}/{k}")
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            yield from differences(x, y, f"{path}[{i}]")
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if not math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-9):
            yield path, a, b
    elif a != b:
        yield path, a, b


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--figures", action="store_true")
    args = p.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for f in ("manifest.json", "runs.jsonl"):
        shutil.copy(SOURCE / f, OUT / f)
    (OUT / "recoveries.jsonl").write_bytes(gzip.decompress((SOURCE / "recoveries.jsonl.gz").read_bytes()))
    manifest = json.loads((OUT / "manifest.json").read_text())
    for f, key in (("runs.jsonl", "runs_sha256"), ("recoveries.jsonl", "recoveries_sha256")):
        if hashlib.sha256((OUT / f).read_bytes()).hexdigest() != manifest[key]:
            print(f"FAIL  {f} is not the recorded file")
            return 1
    print("pass  the recorded files are unchanged\n...   redoing the analysis", flush=True)
    M = json.loads(json.dumps(analyze(OUT)))
    d = list(differences(json.loads((SOURCE / "metrics.json").read_text()), M))
    for path, a, b in d[:20]:
        print(f"      {path}: published {a}, here {b}")
    print("pass  every number equals the published one" if not d else f"FAIL  {len(d)} numbers differ")
    pct = lambda v: f"{100 * v[0]:+.1f} [{100 * v[1]:+.1f}, {100 * v[2]:+.1f}]"
    H = M["hypotheses"]
    print(f"\nPrimary comparison, points:       {pct(H[next(k for k in H if k.startswith('primary'))])}")
    print(f"Model names the faulty step:      {100 * M['locator']['top1'][0]:.1f}% (chance {100 * M['locator']['chance']:.1f}%)")
    print(f"Break-even accuracy:              {100 * M['break_even_accuracy']:.0f}%")
    if args.figures:
        for f in ("fig7_main_result", "fig8_policies"):
            subprocess.run([sys.executable, ROOT / "figures" / f"{f}.py", OUT, OUT / f"{f}.png"], check=True)
        print(f"Figures are in {OUT.relative_to(ROOT)}")
    return 1 if d else 0


if __name__ == "__main__":
    raise SystemExit(main())
